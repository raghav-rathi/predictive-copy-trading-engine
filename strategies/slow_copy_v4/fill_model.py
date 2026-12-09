"""Queue-aware ALO fill model for slow_copy_v4 (batch 60).

Replaces the touch-fill rule of batches 57-59 (``slow_copy_book.
book.attempt_leg``: a buy fills iff the next bar's low <= the
leader price). The touch rule overstates fills: in a real book,
a limit order at price L sits behind a queue at L, and a bar
that merely touches L does not guarantee the follower's order
traded — the queue ahead absorbs the flow at that level.

Grounding
---------
* Albers et al., "Fill Probability and Adverse Selection in
  Limit Order Markets" (arXiv:2502.18625): fill probability and
  post-fill returns trade off against queue position —
  front-of-queue fills can be positive-selection, back-of-queue
  fills are negative-selection. A slow follower joining at the
  leader's price is at the BACK of the queue, so the model must
  assume adverse selection: fills happen only when the market
  moves through the level, i.e. precisely when the fill is
  adversely selected.
* stratmill, "Your limit order didn't fill"
  (https://stratmill.com/blog/your-limit-order-didnt-fill/):
  touch is not a fill; model a fill as a trade-through of the
  limit price within N bars, or volume-at-level vs a
  queue-ahead estimate. With 1h candles we have no
  volume-at-price, so this model uses the strict trade-through
  rule below as the queue proxy: only a bar that trades
  strictly through L proves the queue ahead cleared.

Model (fixed a priori — see CALIBRATION.md)
--------------------------------------------
* Patience: the next ``PATIENCE_BARS`` = 3 1h bars after the
  leader's fill time (first bar starting strictly after it).
  The leader holds >= 4h median, so a 3h entry wait is
  consistent with slow copying.
* Slippage cap first, per bar: if a bar's open is > 0.1%
  worse than the leader price, that bar cannot fill; the next
  bar is tried. If every bar in the window trips the cap, the
  miss reason is ``slippage-cap``.
* Trade-through: a buy fills in the first bar whose low is
  STRICTLY below the leader price (``low < L``); a sell fills
  in the first bar whose high is STRICTLY above it
  (``high > L``). A touch (``low == L`` / ``high == L``) does
  NOT fill. A filled leg executes at the leader price (ALO at
  that price or better, modelled at the leader price — no price
  improvement credited).
* No bar in the window -> ``no-bar``; bars pass the cap but
  none trades through -> ``no-trade-through``.
* Maker fee 0.00015 per filled leg on the $1,000 notional
  ($0.15/leg), same as batches 57-59.

The touch model is kept as a diagnostic only
(:func:`attempt_leg_touch`): the run reports the fill rate
under BOTH models so the size of the touch-fill overstatement
is visible, but the book and the gate use the trade-through
model.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

COINS = ("BTC", "ETH", "HYPE")
NOTIONAL_USD = 1_000.0
MAKER_FEE_RATE = 0.00015  # per filled leg, on notional
SLIPPAGE_CAP = 0.001      # 0.1%: bar open worse than leader px -> skip bar
PATIENCE_BARS = 3         # 1h bars of patience after the leader fill


def bars_after(df: pd.DataFrame, fill_ts_ms: int,
               n_bars: int = PATIENCE_BARS) -> list[dict]:
    """The next ``n_bars`` 1h bars starting strictly after
    ``fill_ts_ms`` (fewer when the cache runs out)."""
    times = df["t"].to_numpy()
    idx = int(np.searchsorted(times, fill_ts_ms, side="right"))
    out = []
    for row in df.iloc[idx:idx + n_bars].itertuples(index=False):
        out.append({"t": int(row.t), "o": float(row.o),
                    "h": float(row.h), "l": float(row.l),
                    "c": float(row.c)})
    return out


def _cap_tripped(side: int, leader_px: float, bar: dict) -> bool:
    """True when the bar's open is > 0.1% worse than the leader
    price (the leg cannot be attempted on this bar)."""
    eps = 1e-9
    if side > 0:
        return bar["o"] > leader_px * (1 + SLIPPAGE_CAP) * (1 + eps)
    return bar["o"] < leader_px * (1 - SLIPPAGE_CAP) * (1 - eps)


def attempt_leg(leader_px: float, side: int, bars: list[dict]) -> dict:
    """Try to fill one ALO leg at the leader's price against
    ``bars`` (the next ``PATIENCE_BARS`` 1h bars).

    ``side`` is +1 for a buy leg and -1 for a sell leg. Returns
    ``{filled, fill_px, reason, bar_index}`` where reason is one
    of "filled" / "no-bar" / "slippage-cap" /
    "no-trade-through" and ``bar_index`` is the 0-based index of
    the filling bar (None when unfilled).
    """
    if not bars:
        return {"filled": False, "fill_px": None, "reason": "no-bar",
                "bar_index": None}
    any_cap_ok = False
    for i, bar in enumerate(bars):
        if _cap_tripped(side, leader_px, bar):
            continue
        any_cap_ok = True
        # Strict trade-through: the market must move THROUGH the
        # level. A touch (low == L / high == L) does not fill —
        # the queue ahead absorbs it.
        if side > 0 and bar["l"] < leader_px:
            return {"filled": True, "fill_px": leader_px,
                    "reason": "filled", "bar_index": i}
        if side < 0 and bar["h"] > leader_px:
            return {"filled": True, "fill_px": leader_px,
                    "reason": "filled", "bar_index": i}
    if not any_cap_ok:
        return {"filled": False, "fill_px": None,
                "reason": "slippage-cap", "bar_index": None}
    return {"filled": False, "fill_px": None,
            "reason": "no-trade-through", "bar_index": None}


def attempt_leg_touch(leader_px: float, side: int,
                      bars: list[dict]) -> dict:
    """DIAGNOSTIC ONLY — the batches 57-59 touch-fill rule applied
    to the same patience window: a buy fills iff the first
    cap-passing bar's low <= the leader price (a touch fills).
    Used to size the touch-fill overstatement; never used by the
    book or the gate."""
    if not bars:
        return {"filled": False, "fill_px": None, "reason": "no-bar",
                "bar_index": None}
    any_cap_ok = False
    for i, bar in enumerate(bars):
        if _cap_tripped(side, leader_px, bar):
            continue
        any_cap_ok = True
        if side > 0 and bar["l"] <= leader_px:
            return {"filled": True, "fill_px": leader_px,
                    "reason": "filled", "bar_index": i}
        if side < 0 and bar["h"] >= leader_px:
            return {"filled": True, "fill_px": leader_px,
                    "reason": "filled", "bar_index": i}
    if not any_cap_ok:
        return {"filled": False, "fill_px": None,
                "reason": "slippage-cap", "bar_index": None}
    return {"filled": False, "fill_px": None,
            "reason": "no-touch", "bar_index": None}


def estimate_fill_rate(round_trips: list[dict],
                       candles: dict[str, pd.DataFrame]) -> dict:
    """Expected ALO fill rate for a wallet's in-scope round trips
    under the trade-through model (and, for comparison, the touch
    model). Each leg is attempted against the next
    ``PATIENCE_BARS`` bars after the leader's fill time.

    Returns {"n_trips", "n_entry_filled", "n_both_filled",
    "entry_fill_rate", "both_fill_rate", "exit_fill_rate_given_entry",
    "touch_both_fill_rate", "miss_reasons": {reason: count}}.
    Rates are None when ``n_trips`` is 0.
    """
    n = len(round_trips)
    if n == 0:
        return {"n_trips": 0, "n_entry_filled": 0, "n_both_filled": 0,
                "entry_fill_rate": None, "both_fill_rate": None,
                "exit_fill_rate_given_entry": None,
                "touch_both_fill_rate": None, "miss_reasons": {}}
    entry_filled = 0
    both_filled = 0
    exit_given_entry = 0
    touch_both = 0
    miss_reasons: dict[str, int] = {}
    for rt in round_trips:
        coin = rt["coin"]
        side = rt["side"]
        df = candles[coin]
        entry_bars = bars_after(df, rt["entry_ts_ms"])
        entry = attempt_leg(rt["entry_px"], side, entry_bars)
        if not entry["filled"]:
            miss_reasons[entry["reason"]] = (
                miss_reasons.get(entry["reason"], 0) + 1)
            continue
        entry_filled += 1
        exit_bars = bars_after(df, rt["exit_ts_ms"])
        exit_leg = attempt_leg(rt["exit_px"], -side, exit_bars)
        if exit_leg["filled"]:
            both_filled += 1
            exit_given_entry += 1
        else:
            miss_reasons["exit:" + exit_leg["reason"]] = (
                miss_reasons.get("exit:" + exit_leg["reason"], 0) + 1)
        # Touch-model comparison on the same legs.
        t_entry = attempt_leg_touch(rt["entry_px"], side, entry_bars)
        if t_entry["filled"]:
            t_exit = attempt_leg_touch(rt["exit_px"], -side, exit_bars)
            if t_exit["filled"]:
                touch_both += 1
    return {
        "n_trips": n,
        "n_entry_filled": entry_filled,
        "n_both_filled": both_filled,
        "entry_fill_rate": entry_filled / n,
        "both_fill_rate": both_filled / n,
        "exit_fill_rate_given_entry": (
            exit_given_entry / entry_filled) if entry_filled else None,
        "touch_both_fill_rate": touch_both / n,
        "miss_reasons": miss_reasons,
    }
