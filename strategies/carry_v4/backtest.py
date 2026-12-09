"""Carry v4 backtest: regime-triggered, per-coin funding carry.

Unlike v2/v3 (one coin held at a time, chosen by 7d-average
funding), v4 deploys EACH coin INDEPENDENTLY on its own daily
regime trigger (see trigger.py): a coin is deployed only on days
when its trailing-30d mean funding is beyond +/-25% APR-equivalent
with >80% of trailing-720h on the same side. Each deployed coin
holds $10,000 fixed notional, no compounding.

State machine per coin, decisions at the 00:00 UTC bar only:

* Flat + trigger direction d != 0 -> OPEN in direction d
  (standard +1: short perp + long spot; reverse -1: long perp +
  short spot). Effective the NEXT hour.
* Holding d + hours held >= 168 (7-day minimum hold) + trigger
  direction is 0 -> CLOSE to flat.
* Holding d + hours held >= 168 + trigger direction is -d ->
  SWITCH direction (close + reopen, switch cost). The flip must
  ALSO clear the rotation bar (execution.should_flip) — in
  practice the opposite trigger being on is the binding
  condition, since a 25% APR swing between directions clears
  the 11.47-point bar by construction.
* Otherwise hold. The minimum hold blocks exits and switches for
  the first 168h of any position.

Simulation convention (same as v2/v3, causal, no lookahead):
funding accrues FIRST to the coin held entering each bar
(earned = NOTIONAL x rate x direction, where direction +1 earns
+rate and -1 earns -rate); the decision for bar i is applied at
the END of bar i, effective hour i+1. Trigger stats are computed
on the full frame BEFORE clipping, so each bar's trailing-720h
stats use only funding rows with t <= the bar's t. Costs are the
honest maker spot+perp model from execution.py; the spot-free
sensitivity re-prices the SAME realised events.

Reverse deployments are reported separately and flagged as an
upper bound: shorting spot requires borrow, whose cost is NOT
modelled. The gate counts only standard-direction net APR.
"""

import numpy as np
import pandas as pd

from strategies.carry_v4 import execution as E
from strategies.carry_v4 import trigger as T
from strategies.carry_v4.funding import COINS

DAY_MS = 24 * 3600 * 1000


def is_midnight(t_ms: int) -> bool:
    """True when ``t_ms`` is a 00:00 UTC hour boundary."""
    return int(t_ms) % DAY_MS == 0


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Per-coin deployment state machine over the hourly frame.

    ``df`` must carry ``fund_<COIN>``, ``mean30d_<COIN>``,
    ``pos30d_<COIN>``, ``neg30d_<COIN>`` (from funding.
    add_trigger_columns). Adds per coin: ``deploy_<COIN>`` (+1
    standard / -1 reverse / 0 flat, the direction held AFTER this
    bar's decision) and ``action_<COIN>`` ("open" / "close" /
    "switch" / "hold" / "flat"). Decisions happen only at 00:00
    UTC bars; every other bar is "hold" (if deployed) or "flat".
    """
    df = df.copy()
    n = len(df)
    times = df["t"].to_numpy(dtype=np.int64)
    mean30d = {c: df[f"mean30d_{c}"].to_numpy(dtype=float) for c in COINS}
    pos30d = {c: df[f"pos30d_{c}"].to_numpy(dtype=float) for c in COINS}
    neg30d = {c: df[f"neg30d_{c}"].to_numpy(dtype=float) for c in COINS}

    for coin in COINS:
        deploy = np.zeros(n, dtype=int)
        action: list = ["flat"] * n
        held = 0
        held_hours = 0
        for i in range(n):
            if not is_midnight(times[i]):
                # No decision today: funding still accrues to the
                # held direction; the state carries over.
                if held != 0:
                    held_hours += 1
                    action[i] = "hold"
                else:
                    action[i] = "flat"
                deploy[i] = held
                continue
            direction = T.evaluate_trigger(
                mean30d[coin][i], pos30d[coin][i], neg30d[coin][i])
            if held == 0:
                if direction != 0:
                    held = direction
                    held_hours = 0
                    action[i] = "open"
                else:
                    action[i] = "flat"
            else:
                held_hours += 1
                can_move = held_hours >= E.MIN_HOLD_HOURS
                if can_move and direction == 0:
                    held = 0
                    held_hours = 0
                    action[i] = "close"
                elif can_move and direction != 0 and direction != held:
                    # Opposite trigger on: flip only if the APR gap
                    # clears the rotation bar. The new direction
                    # earns -mean*held per hour, the old direction
                    # earns +mean*held; once the trigger flips the
                    # gap is 2 x |mean| APR, which always clears
                    # the 11.47-point bar at a +/-25% trigger — the
                    # bar is kept as an explicit guard for symmetry
                    # with v3, not because it can bind here.
                    m = mean30d[coin][i]
                    if E.should_flip(-m * held, m * held):
                        held = direction
                        held_hours = 0
                        action[i] = "switch"
                    else:
                        action[i] = "hold"
                else:
                    action[i] = "hold"
            deploy[i] = held
        df[f"deploy_{coin}"] = deploy
        df[f"action_{coin}"] = action
    return df


def simulate(df: pd.DataFrame, leg_change_cost: float | None = None,
             spot_free: bool = False) -> dict:
    """Run the funding-accrual simulation over a signal frame.

    ``df`` must carry ``fund_<COIN>`` and ``deploy_<COIN>`` /
    ``action_<COIN>`` (from add_signals). ``leg_change_cost``
    overrides the per-leg-change cost in USD (default: the honest
    spot+perp maker cost from execution.py); pass
    ``execution.SPOT_FREE_OPEN_CLOSE_USD`` for the spot-free
    sensitivity. Returns a results dict with per-coin funding,
    fees, net, APR (standard and reverse split), deployments,
    hours invested, and events.
    """
    if leg_change_cost is None:
        leg_change_cost = E.OPEN_CLOSE_COST_USD
    switch_cost = 2.0 * leg_change_cost

    n = len(df)
    fund = {c: df[f"fund_{c}"].to_numpy(dtype=float) for c in COINS}
    deploy = {c: df[f"deploy_{c}"].to_numpy(dtype=int) for c in COINS}
    action = {c: df[f"action_{c}"].to_numpy(dtype=object) for c in COINS}

    per_coin = {}
    total = {"funding_earned_usd": 0.0, "fees_usd": 0.0, "net_usd": 0.0,
             "invested_hours": 0, "opens": 0, "closes": 0, "switches": 0}
    for coin in COINS:
        held = 0
        funding_earned = 0.0
        funding_std = 0.0
        funding_rev = 0.0
        fees = 0.0
        invested_hours = 0
        invested_std = 0
        invested_rev = 0
        opens = closes = switches = 0
        events = []
        for i in range(n):
            # 1) funding accrues to the direction held entering bar i.
            if held != 0:
                earn = E.NOTIONAL * fund[coin][i] * held
                funding_earned += earn
                invested_hours += 1
                if held > 0:
                    funding_std += earn
                    invested_std += 1
                else:
                    funding_rev += earn
                    invested_rev += 1
            # 2) apply this bar's decision (effective hour i+1).
            act = action[coin][i]
            if act == "open":
                fees += leg_change_cost
                opens += 1
                held = int(deploy[coin][i])
                events.append((int(df["t"].iloc[i]), None, held, "open"))
            elif act == "close":
                fees += leg_change_cost
                closes += 1
                events.append((int(df["t"].iloc[i]), held, None, "close"))
                held = 0
            elif act == "switch":
                fees += switch_cost
                switches += 1
                new = int(deploy[coin][i])
                events.append((int(df["t"].iloc[i]), held, new, "switch"))
                held = new
        # Close any deployment still open at the end of the window.
        if held != 0:
            fees += leg_change_cost
            closes += 1
            events.append((int(df["t"].iloc[n - 1]), held, None,
                           "close@window-end"))
            held = 0
        net = funding_earned - fees
        apr = net / E.NOTIONAL * 8760.0 / n * 100.0 if n else 0.0
        # Standard-direction APR (gate-eligible): standard funding
        # minus the fees attributable to standard deployments. Fees
        # are split pro-rata by invested hours; a coin with no
        # standard hours carries no standard fees.
        if invested_hours:
            fees_std = fees * invested_std / invested_hours
            fees_rev = fees * invested_rev / invested_hours
        else:
            fees_std = fees_rev = 0.0
        net_std = funding_std - fees_std
        net_rev = funding_rev - fees_rev
        apr_std = (net_std / E.NOTIONAL * 8760.0 / n * 100.0
                   if n else 0.0)
        apr_rev = (net_rev / E.NOTIONAL * 8760.0 / n * 100.0
                   if n else 0.0)
        per_coin[coin] = {
            "hours": invested_hours,
            "hours_std": invested_std,
            "hours_rev": invested_rev,
            "funding_usd": funding_earned,
            "funding_std_usd": funding_std,
            "funding_rev_usd": funding_rev,
            "fees_usd": fees,
            "fees_std_usd": fees_std,
            "fees_rev_usd": fees_rev,
            "net_usd": net,
            "net_std_usd": net_std,
            "net_rev_usd": net_rev,
            "apr_pct": apr,
            "apr_std_pct": apr_std,
            "apr_rev_pct": apr_rev,
            "opens": opens,
            "closes": closes,
            "switches": switches,
            "events": events,
        }
        total["funding_earned_usd"] += funding_earned
        total["fees_usd"] += fees
        total["net_usd"] += net
        total["invested_hours"] += invested_hours
        total["opens"] += opens
        total["closes"] += closes
        total["switches"] += switches
    total["apr_pct"] = (total["net_usd"] / (E.NOTIONAL * len(COINS))
                        * 8760.0 / n * 100.0 if n else 0.0)
    return {"bars": n, "per_coin": per_coin, **total}
