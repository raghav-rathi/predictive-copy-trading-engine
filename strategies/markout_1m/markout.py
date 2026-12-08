"""Signed 1m-grid markout scoring for markout_1m (batch 59).

The math is ``strategies.markout_scorer.markout``'s, reused by
import — this module fixes the horizon set to what the 1m grid
can resolve (60s / 300s / 600s) and scores all three from ONE
1m ``CandleCache`` price lookup, so the three horizons are
directly comparable on the same price grid.

Definitions (Zhai; see the markout_scorer docstring)::

    markout_bp = side_sign * (mid(t + Δ) - px) / px * 10_000

Signing is DIR-FIRST (batch-57 lesson, carried by
``markout_scorer.markout.side_sign`` and re-exported here):
``dir`` ("Open Long" / "Close Short" = buy; "Open Short" /
"Close Long" = sell) decides the sign; Hyperliquid ``side`` is
only a fallback ("B" = bid/buy, "A" = ask/sell). Signing from
``side`` alone inverts sells — batch 57's fade book did exactly
that and its gate-A decile was backwards. Never sign from
``side`` alone.

Per wallet per window, markouts are averaged weighted by fill
notional (px * sz). Net-of-fee PnL (Σ closedPnl − fee) and the
fills-only max drawdown are also reported (see CALIBRATION.md
for the fills-only caveat).
"""

from __future__ import annotations

import math

from strategies.markout_scorer import markout as M
from strategies.markout_scorer.markout import (  # noqa: F401  (re-exported)
    fill_notional,
    fill_price,
    fill_time_ms,
    max_drawdown_usd,
    net_pnl,
    notional_weighted_markout,
    side_sign,
    signed_markout_bp,
)

HORIZONS_S = (60, 300, 600)  # 1m / 5m / 10m, all on the 1m grid
MIN_FILLS_PER_WINDOW = 10  # wallet must clear this in EACH window to rank


def score_wallet(fills: list, price_at_ms) -> dict:
    """Score one wallet in one window at every horizon in
    ``HORIZONS_S``.

    ``price_at_ms`` is ``(coin, t_ms) -> price | None`` — the 1m
    ``CandleCache`` lookup (close of the 1m candle containing
    t + horizon). Returns fills counted, per-horizon
    notional-weighted mean signed markout (bp) with coverage
    counts, net-of-fee PnL, and max drawdown from the
    cumulative-PnL curve. A fill contributes to a horizon only
    when a price covers t + horizon; coverage counts are
    reported alongside every number.
    """
    fills = sorted(fills, key=M.fill_time_ms)
    out = {
        "fills": len(fills),
        "coins": sorted({str(f.get("coin", "")) for f in fills if f.get("coin")}),
        "net_pnl_usd": 0.0,
        "max_dd_usd": 0.0,
    }
    for horizon_s in HORIZONS_S:
        out[f"markout_{horizon_s}s_bp"] = None
        out[f"markout_{horizon_s}s_n"] = 0
    weighted: dict[int, float] = {h: 0.0 for h in HORIZONS_S}
    weights: dict[int, float] = {h: 0.0 for h in HORIZONS_S}
    pnl_curve = []
    for fill in fills:
        out["net_pnl_usd"] += M.net_pnl(fill)
        pnl_curve.append((M.fill_time_ms(fill), M.net_pnl(fill)))
        notional = M.fill_notional(fill)
        for horizon_s in HORIZONS_S:
            m = M.signed_markout_bp(fill, price_at_ms, horizon_s)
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
    out["max_dd_usd"] = M.max_drawdown_usd(pnl_curve)
    return out


def score_wallets(wallet_fills: dict, price_at_ms) -> dict:
    """Score every wallet: {label: score dict}."""
    return {label: score_wallet(fills, price_at_ms)
            for label, fills in wallet_fills.items()}


def rank_wallets(scores: dict, horizon_s: int = 60,
                 min_fills: int = MIN_FILLS_PER_WINDOW) -> list:
    """Labels ranked best-to-worst by notional-weighted markout at
    a horizon, restricted to wallets with >= ``min_fills`` fills
    and a computable markout. Returns [(label, markout_bp), ...]."""
    key = f"markout_{horizon_s}s_bp"
    ranked = [
        (label, s[key])
        for label, s in scores.items()
        if s["fills"] >= min_fills and s[key] is not None
    ]
    ranked.sort(key=lambda pair: pair[1], reverse=True)
    return ranked
