"""Persistence test for markout_1m (batch 59).

Same gate as batches 57–58 (ledger experiment #2): Spearman
rank correlation of the wallets' notional-weighted signed
markout rankings between two adjacent windows, computed with
numpy only (no scipy). Gate: Spearman rho > 0.3 with >= 8
qualifying wallets (>= 10 fills in each window). Below 8
qualifying wallets the result is INCONCLUSIVE — rho and n are
reported, no pass/fail is claimed.

The difference from batch 58 is the horizon set: 60s / 300s /
600s scored from the 1m grid over two adjacent 36h windows
that fit inside the retained 1m range, so the 60s gate — the
one Zhai's paper is actually about — is evaluable for the
first time.
"""

from __future__ import annotations

from strategies.markout_scorer import persistence as P

GATE_RHO = P.GATE_RHO  # 0.3
MIN_FILLS_PER_WINDOW = P.MIN_FILLS_PER_WINDOW  # 10
MIN_QUALIFYING_WALLETS = P.MIN_QUALIFYING_WALLETS  # 8

HORIZONS_S = (60, 300, 600)


def spearman(x, y) -> float:
    """Spearman rank correlation (numpy only). NaN when either
    side is constant, empty, or length-mismatched."""
    return P.spearman(x, y)


def persistence(scores_w1: dict, scores_w2: dict,
                horizon_s: int = 60,
                min_fills: int = MIN_FILLS_PER_WINDOW) -> dict:
    """Spearman rho between W1 and W2 wallet rankings at one
    horizon. Returns {"rho", "n", "labels", "w1", "w2",
    "verdict"} where verdict is PASS (rho > 0.3, n >= 8), FAIL
    (rho <= 0.3, n >= 8), INCONCLUSIVE (n < 8), or NO_DATA
    (rho is NaN)."""
    return P.persistence(scores_w1, scores_w2, horizon_s=horizon_s,
                         min_fills=min_fills)


def persistence_all(scores_w1: dict, scores_w2: dict,
                    horizons=HORIZONS_S) -> dict:
    """Persistence at every horizon: {horizon_s: result dict}."""
    return {h: persistence(scores_w1, scores_w2, horizon_s=h)
            for h in horizons}
