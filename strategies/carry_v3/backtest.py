"""Carry v3 backtest: STRICTER persistence-gated funding carry (batch 59).

State machine over the hourly bars (one coin held at a time,
short perp + long spot, $10,000 fixed notional, no compounding):

- Flat + a coin passes the STRICT v3 gate (trailing-24h mean
  funding > 0.0025%/hr AND the current hour's rate exceeds the
  trailing-24h mean) -> OPEN on the gated coin with the highest
  7d avg. (Live paper would ALSO require
  check_predicted_agreement(); the backtest cannot — no
  historical predicted-funding series exists. See gate.py and
  README.md.)
- Holding H + hours held >= 168 (7-day minimum hold) + H's
  trailing-24h mean funding < 0 -> CLOSE to flat (the short perp
  now PAYS funding; the carry has inverted).
- Holding H + hours held >= 168 + another coin is gated and its
  expected APR beats H's by more than 2x the rotation cost
  (execution.should_rotate, 11.26 APR points) -> SWITCH.
- Otherwise hold. In particular the minimum hold blocks exits
  and switches for the first 168h of any position, even if the
  gate fails in the meantime.

COLUMN ENCODING (same deviation as carry_v2 /
delta_neutral_funding_farm): market-neutral, so the standard
signal columns encode farm state:

    long_entry  -- open the carry (or open the new leg of a switch)
    short_entry -- always False (unused)
    long_exit   -- close the carry to flat (or close the old leg)
    short_exit  -- always False (unused)
    farm_coin   -- coin held AFTER this bar's signal (None if flat)
    farm_action -- "open" / "close" / "switch" / "hold" / "flat"

The custom runner (run_backtest.py) reads farm_coin/farm_action
directly. All conditions read bar-i funding (means through bar i);
the runner applies the decision at the END of bar i, so funding
for hour i accrues to the coin held entering bar i. No lookahead.

Simulation convention (same as carry_v2): funding accrues FIRST
to the held coin each bar; costs are the blended maker/IOC-fallback
costs from execution.py. simulate() takes an optional
``leg_cost`` so the runner can report pure-maker and all-taker
sensitivities on the SAME signal path (same opens/closes/
switches, different cost per leg) — the sensitivities re-price
the realised events, they do not re-run the gate.
"""

import numpy as np
import pandas as pd

from strategies.carry_v3 import execution as E
from strategies.carry_v3.gate import COINS, GATE_RATE


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    le = np.zeros(n, dtype=bool)
    se = np.zeros(n, dtype=bool)
    lx = np.zeros(n, dtype=bool)
    sx = np.zeros(n, dtype=bool)
    farm_coin: list = [None] * n
    farm_action: list = ["flat"] * n

    gate_top = df["gate_top"].to_numpy(dtype=object)
    rates_7d = {c: df[f"fund_7d_{c}"].to_numpy(dtype=float) for c in COINS}
    rates_24h = {c: df[f"fund_24h_{c}"].to_numpy(dtype=float) for c in COINS}

    held = None
    held_hours = 0
    for i in range(n):
        top = gate_top[i]
        # pandas 3 infers a str dtype for string columns and stores
        # missing as NaN, so a flat bar reads back as float('nan'),
        # not None. Normalise every missing form to None here, or a
        # flat bar opens a carry on a coin literally called 'nan'
        # (KeyError in rates_24h) — this is what failed CI in v2.
        if pd.isna(top):
            top = None
        if held is None:
            if top is not None:
                le[i] = True
                held = str(top)
                held_hours = 0
                farm_action[i] = "open"
            else:
                farm_action[i] = "flat"
        else:
            held_hours += 1
            can_move = held_hours >= E.MIN_HOLD_HOURS
            held_24h = rates_24h[held][i]
            if can_move and not np.isnan(held_24h) and held_24h < 0:
                lx[i] = True
                held = None
                held_hours = 0
                farm_action[i] = "close"
            elif (
                can_move
                and top is not None
                and str(top) != held
                and E.should_rotate(rates_7d[str(top)][i], rates_7d[held][i])
            ):
                lx[i] = True
                le[i] = True
                held = str(top)
                held_hours = 0
                farm_action[i] = "switch"
            else:
                farm_action[i] = "hold"
        farm_coin[i] = held

    df["long_entry"] = le
    df["short_entry"] = se
    df["long_exit"] = lx
    df["short_exit"] = sx
    # Explicit object dtype: pandas 3 would otherwise infer a str
    # dtype for farm_coin and store flat bars as NaN instead of
    # None, breaking the flat/held contract (and assertIsNone-style
    # checks) downstream.
    df["farm_coin"] = pd.Series(farm_coin, index=df.index, dtype=object)
    df["farm_action"] = farm_action
    return df


def simulate(df: pd.DataFrame, leg_cost: float | None = None) -> dict:
    """Run the funding-accrual simulation over a signal frame.

    ``df`` must carry fund_<COIN> and farm_coin / farm_action
    (from gate.add_indicators + backtest.add_signals). ``leg_cost``
    overrides the per-leg cost (default: the blended maker/IOC-
    fallback cost from execution.py); pass
    execution.PURE_MAKER_LEG_COST or execution.ALL_TAKER_LEG_COST
    for the sensitivities. Returns a results dict with gross
    funding, fees, net, APR, switches, opens/closes, hours
    invested and per-coin attribution (including per-coin APR).
    """
    if leg_cost is None:
        leg_cost = E.BLENDED_LEG_COST
    open_close_cost = E.LEGS_PER_OPEN_CLOSE * E.NOTIONAL * leg_cost
    switch_cost = E.LEGS_PER_SWITCH * E.NOTIONAL * leg_cost

    n = len(df)
    fund = {c: df[f"fund_{c}"].to_numpy(dtype=float) for c in COINS}
    coin_held = df["farm_coin"].to_numpy()
    action = df["farm_action"].to_numpy()

    held = None
    funding_earned = 0.0
    fees = 0.0
    invested_hours = 0
    switches = 0
    opens = 0
    closes = 0
    events = []
    per_coin = {
        c: {"hours": 0, "funding_usd": 0.0, "switches_to": 0, "opens": 0}
        for c in COINS
    }

    for i in range(n):
        # 1) funding accrues to the coin held entering this bar.
        if held is not None:
            earn = E.NOTIONAL * fund[held][i]
            funding_earned += earn
            per_coin[held]["funding_usd"] += earn
            per_coin[held]["hours"] += 1
            invested_hours += 1
        # 2) apply this bar's carry decision (effective hour i+1).
        act = action[i]
        if act == "open":
            fees += open_close_cost
            opens += 1
            held = str(coin_held[i])
            per_coin[held]["opens"] += 1
            events.append((int(df["t"].iloc[i]), None, held, "open"))
        elif act == "close":
            fees += open_close_cost
            closes += 1
            events.append((int(df["t"].iloc[i]), held, None, "close"))
            held = None
        elif act == "switch":
            fees += switch_cost
            switches += 1
            new = str(coin_held[i])
            per_coin[new]["switches_to"] += 1
            events.append((int(df["t"].iloc[i]), held, new, "switch"))
            held = new

    # Close any carry still open at the end of the window.
    if held is not None:
        fees += open_close_cost
        closes += 1
        events.append((int(df["t"].iloc[n - 1]), held, None, "close@window-end"))
        held = None

    net = funding_earned - fees
    apr = net / E.NOTIONAL * 8760.0 / n * 100.0 if n else 0.0
    for c in COINS:
        pc = per_coin[c]
        # Per-coin APR: that coin's funding, annualised over the
        # WHOLE window (not just its held hours), so the coins sum
        # to the gross APR before fees.
        pc["apr_pct"] = (
            pc["funding_usd"] / E.NOTIONAL * 8760.0 / n * 100.0 if n else 0.0
        )
    return {
        "bars": n,
        "funding_earned_usd": funding_earned,
        "fees_usd": fees,
        "net_usd": net,
        "apr_pct": apr,
        "switches": switches,
        "opens": opens,
        "closes": closes,
        "invested_hours": invested_hours,
        "invested_pct": 100.0 * invested_hours / n if n else 0.0,
        "per_coin": per_coin,
        "events": events,
        "gate_rate": GATE_RATE,
        "leg_cost": leg_cost,
    }
