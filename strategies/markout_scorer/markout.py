"""Signed markout scoring for the markout scorer (batch 57).

Definitions
-----------
Signed markout of one fill at horizon ``Δ`` (basis points)::

    markout_bp = side_sign * (mid(t + Δ) - px) / px * 10_000

where ``side_sign`` is +1 for a buy (Open Long / Close Short) and
-1 for a sell (Open Short / Close Long), ``px`` is the fill price,
and ``mid(t + Δ)`` is the market price Δ after the fill. Positive
means the trade was "right" ex post: the price moved in the
taker's favour after they traded — the adverse-selection measure
Zhai ranks wallets by.

Price source: the close of the candle containing t + Δ (see
``fetch.CandleCache``). Horizons reported from live data: 60s
(1m candles), 10min (5m candles), 15min (15m candles — full
two-window coverage, robustness check). Each horizon is only
computed over fills whose t + Δ is covered by that interval's
retention window; coverage counts are reported alongside every
number because 1m retention (~3.5 days) does not reach the W1
window at all — see CALIBRATION.md.

10-SECOND LIMITATION (read before quoting any 10s number)
--------------------------------------------------------
Public REST 1m candles cannot resolve a 10s markout: the finest
public price grid is 60s. :func:`markout_10s` below is implemented
against an explicit mid-price *series* parameter so it is testable
and usable if a finer feed (WebSocket trades / L2) is ever wired
in — but this module NEVER reports a 10s markout from 1m candles.
Any 10s figure attributed to this run is fabricated.

Net-of-fee PnL and drawdown
---------------------------
Net PnL per wallet per window = Σ (closedPnl − fee) over fills in
the window (Hyperliquid fill fields; ``closedPnl`` is 0 on opens).
Max drawdown is the worst peak-to-trough decline of the cumulative
net-PnL curve ordered by fill time. Approximation, documented in
CALIBRATION.md: fills-only, open positions are NOT marked to
market — they are marked at the last fill price only implicitly
(they contribute nothing until closed). Treat DD as a lower bound
on the true drawdown.
"""

from __future__ import annotations

import math

import numpy as np

HORIZONS_S = (60, 600, 900)  # horizons reportable from candle data
# Price grid per horizon: 60s needs 1m candles, 600s uses 5m
# candles (close of the 5m candle containing t + 10min), 900s uses
# 15m candles. A horizon is only scored over fills its grid covers.
HORIZON_INTERVAL = {60: "1m", 600: "5m", 900: "15m"}
MIN_FILLS_PER_WINDOW = 10  # wallet must clear this in EACH window to rank


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def side_sign(fill: dict) -> int:
    """+1 for a buy, -1 for a sell, 0 when direction is unreadable.

    Primary source is ``dir`` ("Open Long" / "Close Short" are buys;
    "Open Short" / "Close Long" are sells). Falls back to Hyperliquid
    ``side``: "B" (bid) = buy, "A" (ask) = sell.
    """
    direction = str(fill.get("dir", "") or "")
    if "Long" in direction:
        return 1 if direction.startswith("Open") else -1
    if "Short" in direction:
        return -1 if direction.startswith("Open") else 1
    side = str(fill.get("side", "") or "").upper()
    if side == "B":
        return 1
    if side == "A":
        return -1
    return 0


def fill_price(fill: dict) -> float:
    return _num(fill.get("px"), 0.0)


def fill_notional(fill: dict) -> float:
    """Notional USD of the fill (px * sz)."""
    return abs(fill_price(fill) * _num(fill.get("sz"), 0.0))


def fill_time_ms(fill: dict) -> int:
    try:
        return int(float(fill.get("time", 0) or 0))
    except (TypeError, ValueError):
        return 0


def signed_markout_bp(fill: dict, price_at_ms, horizon_s: int) -> float | None:
    """Signed markout (bp) of one fill at ``horizon_s`` seconds.

    ``price_at_ms`` is a callable (coin, t_ms) -> price | None.
    Returns None when the fill direction is unreadable, the fill
    price is non-positive, or no price covers t + horizon.
    """
    sign = side_sign(fill)
    px = fill_price(fill)
    if sign == 0 or px <= 0:
        return None
    coin = str(fill.get("coin", "") or "")
    future = price_at_ms(coin, fill_time_ms(fill) + horizon_s * 1000)
    if future is None or future <= 0:
        return None
    return sign * (future - px) / px * 10_000.0


def markout_10s(mid_series, fill: dict) -> float | None:
    """Signed 10s markout against an explicit mid-price series.

    ``mid_series`` is an iterable of (t_ms, mid_price) sorted by
    time — e.g. from a WebSocket trade feed, NOT from 1m candles.
    The markout price is the first mid at or after t + 10_000ms.
    Returns None when the series does not cover t + 10s. This
    function exists so the 10s horizon is implemented and tested;
    it is never fed 1m-candle data by this package.
    """
    sign = side_sign(fill)
    px = fill_price(fill)
    if sign == 0 or px <= 0:
        return None
    target = fill_time_ms(fill) + 10_000
    future = None
    for t_ms, mid in mid_series:
        if t_ms >= target:
            future = mid
            break
    if future is None or future <= 0:
        return None
    return sign * (future - px) / px * 10_000.0


def net_pnl(fill: dict) -> float:
    """Net PnL contribution of one fill: closedPnl minus fee."""
    return _num(fill.get("closedPnl"), 0.0) - _num(fill.get("fee"), 0.0)


def max_drawdown_usd(pnl_by_time: list) -> float:
    """Worst peak-to-trough decline (USD, >= 0) of a cumulative-PnL
    curve. ``pnl_by_time`` is [(t_ms, net_pnl), ...] in time order.
    """
    peak = 0.0
    worst = 0.0
    running = 0.0
    for _, pnl in sorted(pnl_by_time):
        running += pnl
        peak = max(peak, running)
        worst = max(worst, peak - running)
    return worst


def score_wallet(fills: list, price_fns) -> dict:
    """Score one wallet in one window.

    ``price_fns`` maps horizon_s -> price lookup callable
    ``(coin, t_ms) -> price | None`` (one per horizon, because each
    horizon reads a different candle interval). Returns fills
    counted, per-horizon notional-weighted mean signed markout (bp)
    with coverage counts, net-of-fee PnL, and max drawdown from the
    cumulative-PnL curve. A fill contributes to a horizon only when
    a price covers t + horizon.
    """
    fills = sorted(fills, key=fill_time_ms)
    out = {
        "fills": len(fills),
        "coins": sorted({str(f.get("coin", "")) for f in fills if f.get("coin")}),
        "net_pnl_usd": 0.0,
        "max_dd_usd": 0.0,
    }
    for horizon_s in HORIZONS_S:
        key = f"markout_{horizon_s}s_bp"
        out[key] = None
        out[f"markout_{horizon_s}s_n"] = 0
    weighted: dict[int, float] = {h: 0.0 for h in HORIZONS_S}
    weights: dict[int, float] = {h: 0.0 for h in HORIZONS_S}
    pnl_curve = []
    for fill in fills:
        out["net_pnl_usd"] += net_pnl(fill)
        pnl_curve.append((fill_time_ms(fill), net_pnl(fill)))
        notional = fill_notional(fill)
        for horizon_s in HORIZONS_S:
            price_at_ms = price_fns[horizon_s]
            m = signed_markout_bp(fill, price_at_ms, horizon_s)
            if m is None or not math.isfinite(m):
                continue
            weighted[horizon_s] += m * notional
            weights[horizon_s] += notional
            out[f"markout_{horizon_s}s_n"] += 1
    for horizon_s in HORIZONS_S:
        if weights[horizon_s] > 0:
            out[f"markout_{horizon_s}s_bp"] = (
                weighted[horizon_s] / weights[horizon_s]
            )
    out["max_dd_usd"] = max_drawdown_usd(pnl_curve)
    return out


def score_wallets(wallet_fills: dict, price_fns) -> dict:
    """Score every wallet: {label: score dict}."""
    return {label: score_wallet(fills, price_fns)
            for label, fills in wallet_fills.items()}


def notional_weighted_markout(fills: list, price_at_ms,
                              horizon_s: int) -> float | None:
    """Standalone notional-weighted mean signed markout (bp) at one
    horizon, or None when no fill in the list has a covering price."""
    weighted = 0.0
    weights = 0.0
    for fill in fills:
        m = signed_markout_bp(fill, price_at_ms, horizon_s)
        if m is None or not math.isfinite(m):
            continue
        w = fill_notional(fill)
        weighted += m * w
        weights += w
    return weighted / weights if weights > 0 else None


def rank_wallets(scores: dict, horizon_s: int = 60,
                 min_fills: int = MIN_FILLS_PER_WINDOW) -> list:
    """Labels ranked best-to-worst by notional-weighted markout at a
    horizon, restricted to wallets with >= ``min_fills`` fills and a
    computable markout. Returns [(label, markout_bp), ...]."""
    key = f"markout_{horizon_s}s_bp"
    ranked = [
        (label, s[key])
        for label, s in scores.items()
        if s["fills"] >= min_fills and s[key] is not None
    ]
    ranked.sort(key=lambda pair: pair[1], reverse=True)
    return ranked
