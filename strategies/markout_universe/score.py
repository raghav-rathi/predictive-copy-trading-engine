"""Scoring + proxy validation for markout_universe.

Scoring reuses ``strategies.markout_scorer.markout`` by import:
signed notional-weighted markouts (Zhai definition), net-of-fee
PnL (Sigma closedPnl - fee) and fills-only max drawdown. The only
difference from batch 57's scorer is the horizon set — this unit
scores 10min / 15min / 60min (600s / 900s / 3600s), all from the
same paged 5m candle grid, so one ``CandleCache`` serves every
horizon and the three horizons are directly comparable.

Proxy validation
----------------
5m candles quantize the markout price to a 5-minute bucket, so a
10min markout from 5m candles is a *proxy* for the 1m-candle
markout. On the overlap where 1m candles exist (roughly the last
3.5 days — 1m retention is ~5,000 bars), the same fills are scored
under both grids and the agreement is reported two ways:

* wallet-level: Spearman between the per-wallet notional-weighted
  10min markouts under the 5m grid vs the 1m grid (n = wallets with
  a computable markout under both grids);
* fill-level: Spearman between the per-fill signed 10min markouts
  under the two grids (n = fills scored under both).

A wallet-level rho near 1 says the 5m grid preserves the ranking
the 1m grid would give; a fill-level rho near 1 says the individual
markouts agree. Both are reported — neither is hidden if it is
weak.

No pandas here either (numpy only, via the markout_scorer imports).
"""

from __future__ import annotations

import math

from strategies.markout_scorer import markout as M
from strategies.markout_scorer import persistence as P

HORIZONS_S = (600, 900, 3600)  # 10min / 15min / 60min, all on 5m candles
MIN_FILLS_PER_WINDOW = 10  # wallet must clear this in EACH window to rank


def score_wallet(fills: list, price_fns) -> dict:
    """Score one wallet in one window at every horizon in
    ``HORIZONS_S``.

    ``price_fns`` maps horizon_s -> ``(coin, t_ms) -> price | None``
    (one per horizon; in this unit all three read the same 5m
    ``CandleCache``). Returns fills counted, per-horizon
    notional-weighted mean signed markout (bp) with coverage counts,
    net-of-fee PnL, and max drawdown from the cumulative-PnL curve.
    A fill contributes to a horizon only when a price covers
    t + horizon.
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
            price_at_ms = price_fns[horizon_s]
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


def score_wallets(wallet_fills: dict, price_fns) -> dict:
    """Score every wallet: {label: score dict}."""
    return {label: score_wallet(fills, price_fns)
            for label, fills in wallet_fills.items()}


def validate_proxy(wallet_fills: dict, price_5m, price_1m,
                   horizon_s: int = 600) -> dict:
    """Agreement between the 5m-grid and 1m-grid markouts at one
    horizon, over the fills both grids can price.

    ``wallet_fills`` is {label: [fills]} (typically the W2 fills —
    W1 has no 1m coverage at all, so its overlap set is empty by
    construction). Returns wallet-level Spearman (per-wallet
    notional-weighted markouts under each grid) and fill-level
    Spearman (per-fill signed markouts under each grid), each with
    its n, plus the per-wallet values for inspection. ``rho`` is NaN
    when the side is empty or constant — reported as-is, never
    replaced with a favourable number.
    """
    wallet_5m: dict[str, float] = {}
    wallet_1m: dict[str, float] = {}
    fill_pairs: list[tuple[float, float]] = []
    for label, fills in wallet_fills.items():
        # Overlap fills only: a fill counts for the comparison only
        # when BOTH grids price t + horizon, so the two wallet
        # markouts are computed over the exact same fill set.
        overlap = []
        for fill in fills:
            a = M.signed_markout_bp(fill, price_5m, horizon_s)
            b = M.signed_markout_bp(fill, price_1m, horizon_s)
            if (a is not None and b is not None
                    and math.isfinite(a) and math.isfinite(b)):
                overlap.append(fill)
                fill_pairs.append((a, b))
        if not overlap:
            continue
        m5 = M.notional_weighted_markout(overlap, price_5m, horizon_s)
        m1 = M.notional_weighted_markout(overlap, price_1m, horizon_s)
        if m5 is not None and m1 is not None:
            wallet_5m[label] = m5
            wallet_1m[label] = m1
    labels = sorted(wallet_5m)
    rho_wallet = (P.spearman([wallet_5m[l] for l in labels],
                             [wallet_1m[l] for l in labels])
                  if labels else float("nan"))
    rho_fill = (P.spearman([a for a, _ in fill_pairs],
                           [b for _, b in fill_pairs])
                if fill_pairs else float("nan"))
    return {
        "horizon_s": horizon_s,
        "rho_wallet": rho_wallet,
        "n_wallets": len(labels),
        "labels": labels,
        "markout_5m_bp": {l: wallet_5m[l] for l in labels},
        "markout_1m_bp": {l: wallet_1m[l] for l in labels},
        "rho_fill": rho_fill,
        "n_fills": len(fill_pairs),
    }
