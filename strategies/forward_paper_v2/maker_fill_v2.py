"""Strict ALO (Add Liquidity Only / post-only) fill simulation primitives
for forward-paper v2 (batch 60, OOS day 2).

This is the v2 fill model. It differs from v1
(``strategies/forward_graduation/maker_fill.py``) in exactly one rule,
and the difference is deliberate:

* v1 fills on a TOUCH: a long limit buy fills when some bar's low is
  at or below the limit (``low <= limit``).
* v2 fills only on a strict TRADE-THROUGH: a long limit buy fills
  only when some bar's low is STRICTLY below the limit
  (``low < limit``); a short limit sell only when some bar's high
  is STRICTLY above the limit (``high > limit``).

A touch is not a trade-through. A resting post-only order at price P
is filled only by a trade AT P or better — but a 1h bar whose low
is exactly P proves only that the price was *quoted* at P (or that
a single trade printed there and the queue ahead of ours took it);
it does not prove our order, sitting behind a queue at P, filled.
https://stratmill.com/blog/your-limit-order-didnt-fill/ makes the
same point: backtests that fill on a touch systematically overstate
maker fill rates. The strict rule is the conservative correction:
a fill requires the price to have traded *through* our limit, i.e.
someone demonstrably paid better than our price, which means the
queue at our price cleared.

Everything else is identical to v1 and imported, not re-implemented:
the 9bp maker-with-adverse-selection-haircut cost model
(``MAKER_HAIRCUT`` from ``strategies.execution_ab.cost_models``),
the 6-bar fill window, the fill-at-limit price, no partial fills,
and the same fee formula as the house harness.

Pure functions only: no I/O, no network, no data files. All
functions here are covered by synthetic-data unit tests in
``test_forward_paper_v2.py``.
"""

from __future__ import annotations

import numpy as np

from strategies.execution_ab.cost_models import MAKER_HAIRCUT

#: The graduation cost model, imported (not re-implemented):
#: maker 0.015%/side + 3bp/side adverse-selection haircut.
COST_MODEL = MAKER_HAIRCUT

#: Round-trip cost in basis points under the graduation model.
ROUND_TRIP_BP = float(COST_MODEL.round_trip_bp)

#: Bars an ALO order rests before it is cancelled unfilled.
#: 6 bars = 6 hours on 1h bars (same as v1).
MAX_FILL_BARS = 6


def trades_through_strict(side: str, limit_px: float,
                          high: float, low: float) -> bool:
    """Does one bar trade STRICTLY through a resting limit price?

    ``side`` is the side of the order being filled: a ``"long"``
    order is a buy (entry long, or exit of a short) and fills only
    when the bar's low is strictly below the limit; a ``"short"``
    order is a sell (entry short, or exit of a long) and fills only
    when the bar's high is strictly above the limit. A touch
    (``low == limit`` / ``high == limit``) does NOT fill — this is
    the v2 correction over v1, which counted touches as fills.
    ``limit_px`` must be a finite positive price.
    """
    if side not in ("long", "short"):
        raise ValueError(f"side must be 'long' or 'short', got {side!r}")
    if not np.isfinite(limit_px) or limit_px <= 0:
        raise ValueError(f"limit_px must be a finite positive price, got {limit_px!r}")
    if side == "long":
        return bool(low < limit_px)
    return bool(high > limit_px)


def first_fill_bar_strict(side: str, limit_px: float,
                          highs: np.ndarray, lows: np.ndarray,
                          start_idx: int,
                          window: int = MAX_FILL_BARS) -> int | None:
    """First bar index in ``[start_idx, start_idx + window)`` that
    trades strictly through the limit price, or ``None``.

    Same contract as v1's ``first_fill_bar`` except the comparison
    is strict. Out-of-range or empty windows return ``None``; NaN
    highs/lows never count as a trade-through.
    """
    if side not in ("long", "short"):
        raise ValueError(f"side must be 'long' or 'short', got {side!r}")
    if window <= 0:
        return None
    n = len(highs)
    lo = max(int(start_idx), 0)
    hi = min(int(start_idx) + int(window), n)
    for i in range(lo, hi):
        h = highs[i]
        l = lows[i]
        if side == "long":
            if np.isfinite(l) and l < limit_px:
                return i
        else:
            if np.isfinite(h) and h > limit_px:
                return i
    return None


def round_trip_fees_usd(entry_px: float, exit_px: float, qty: float,
                        fee_rate: float, slippage_rate: float) -> float:
    """Fees charged on one round trip: (fee + slippage) per side.

    Same formula as the house harness (``strategies/backtest.py``)
    and v1: the per-side rate applies to the entry notional plus
    the exit notional. Under the graduation model this is 9bp
    round trip.
    """
    return (fee_rate + slippage_rate) * (entry_px * qty + exit_px * qty)


def gross_pnl_usd(side: str, entry_px: float, exit_px: float,
                  qty: float) -> float:
    """Gross PnL of a round trip, before fees."""
    if side == "long":
        return (exit_px - entry_px) * qty
    if side == "short":
        return (entry_px - exit_px) * qty
    raise ValueError(f"side must be 'long' or 'short', got {side!r}")
