"""ALO (Add Liquidity Only / post-only) fill simulation primitives.

The forward-paper harness (``strategies/forward_paper``) replays the
graduated winners with the house execution convention — a signal
executes at the next bar's open, guaranteed. That is a taker
assumption wearing a maker cost model: it charges the 9bp
maker-haircut costs but never asks whether a resting maker order
would actually have filled.

This module simulates the fill itself, for a maker-only desk:

* An order is posted as a limit at a stated price (the signal
  bar's close for entries, the trigger bar's close for exits).
* It fills ONLY if a later bar trades through the limit price
  within ``MAX_FILL_BARS`` bars (6): a long limit buy fills when
  some bar's low is at or below the limit; a short limit sell
  fills when some bar's high is at or above it. A touch counts
  (``low <= limit`` / ``high >= limit``) — the order is resting
  at the touch, and a trade at that price fills it.
* The fill price is the limit price. No partial fills: the whole
  order fills at the first bar that trades through, or it never
  fills.
* If no bar trades through within the window, the order is
  cancelled unfilled. A cancelled entry means no trade at all
  (the signal is consumed); a cancelled exit means the position
  stays open and the exit is re-posted (see ``runner.py``).

What is NOT modelled (honest limits, see CALIBRATION.md): queue
position — a real post-only order behind a large queue at the same
price may not fill even when the price trades through; and the
fill is assumed to be the full size. The 3bp/side adverse-
selection haircut in the cost model is the compensation for the
selection part of that gap, not for queue effects.

Pure functions only: no I/O, no network, no data files. All
functions here are covered by synthetic-data unit tests in
``test_forward_graduation.py``.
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
#: 6 bars = 6 hours on 1h bars: long enough for normal mean
#: reversion to the signal close, short enough that a stale
#: order does not chase a market that has run away.
MAX_FILL_BARS = 6


def trades_through(side: str, limit_px: float, high: float, low: float) -> bool:
    """Does one bar trade through a resting limit price?

    ``side`` is the side of the order being filled: a ``"long"``
    order is a buy (entry long, or exit of a short) and fills
    when the bar's low reaches the limit; a ``"short"`` order is
    a sell (entry short, or exit of a long) and fills when the
    bar's high reaches the limit. A touch counts as a trade-
    through. ``limit_px`` must be a finite positive price.
    """
    if side not in ("long", "short"):
        raise ValueError(f"side must be 'long' or 'short', got {side!r}")
    if not np.isfinite(limit_px) or limit_px <= 0:
        raise ValueError(f"limit_px must be a finite positive price, got {limit_px!r}")
    if side == "long":
        return bool(low <= limit_px)
    return bool(high >= limit_px)


def first_fill_bar(side: str, limit_px: float,
                   highs: np.ndarray, lows: np.ndarray,
                   start_idx: int, window: int = MAX_FILL_BARS) -> int | None:
    """First bar index in ``[start_idx, start_idx + window)`` that trades through.

    Returns the index of the first bar whose range reaches the
    limit price, or ``None`` when no bar in the window does.
    ``start_idx`` is the first bar the order is live on (the bar
    after the posting bar). Out-of-range or empty windows return
    ``None``; NaN highs/lows never count as a trade-through.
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
            if np.isfinite(l) and l <= limit_px:
                return i
        else:
            if np.isfinite(h) and h >= limit_px:
                return i
    return None


def round_trip_fees_usd(entry_px: float, exit_px: float, qty: float,
                        fee_rate: float, slippage_rate: float) -> float:
    """Fees charged on one round trip: (fee + slippage) per side.

    Same formula as the house harness (``strategies/backtest.py``):
    the per-side rate applies to the entry notional plus the exit
    notional. Under the graduation model this is 9bp round trip.
    """
    return (fee_rate + slippage_rate) * (entry_px * qty + exit_px * qty)


def gross_pnl_usd(side: str, entry_px: float, exit_px: float, qty: float) -> float:
    """Gross PnL of a round trip, before fees."""
    if side == "long":
        return (exit_px - entry_px) * qty
    if side == "short":
        return (entry_px - exit_px) * qty
    raise ValueError(f"side must be 'long' or 'short', got {side!r}")
