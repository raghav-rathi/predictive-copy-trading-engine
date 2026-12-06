"""Persistence test for the markout scorer (batch 57).

Zhai's claim, replicated here: wallets ranked by notional-weighted
markout in one 10-day window keep their ranking in the adjacent
10-day window (Spearman ρ ≈ 0.52 in the paper's full-book
reconstruction). This module computes the Spearman rank
correlation between the two windows' wallet rankings.

Spearman is implemented with numpy only (no scipy): ranks with
average ties, then Pearson on the ranks.

GATE (ledger experiment #2): Spearman ρ > 0.3 out-of-sample.
A wallet qualifies only with >= 10 fills in EACH window
(``MIN_FILLS_PER_WINDOW``). If fewer than 8 wallets qualify, the
result is INCONCLUSIVE — ρ and n are reported, no pass/fail is
claimed, because a rank correlation on a handful of wallets is
noise, not evidence.
"""

from __future__ import annotations

import numpy as np

MIN_FILLS_PER_WINDOW = 10
MIN_QUALIFYING_WALLETS = 8
GATE_RHO = 0.3


def ranks(values) -> np.ndarray:
    """Ranks with average ties (1 = smallest). numpy only."""
    values = np.asarray(values, dtype=float)
    order = np.argsort(values, kind="stable")
    sorted_vals = values[order]
    rank_arr = np.empty(len(values), dtype=float)
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0  # 1-based average rank
        rank_arr[order[i:j + 1]] = avg_rank
        i = j + 1
    return rank_arr


def spearman(x, y) -> float:
    """Spearman rank correlation of two equal-length sequences.

    Returns NaN when either side is constant (no rank variance) or
    the inputs are empty / length-mismatched.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.shape != y.shape or len(x) == 0:
        return float("nan")
    rx, ry = ranks(x), ranks(y)
    if np.std(rx) == 0 or np.std(ry) == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def qualifying_wallets(scores_w1: dict, scores_w2: dict,
                       min_fills: int = MIN_FILLS_PER_WINDOW,
                       horizon_s: int = 60) -> list:
    """Labels with >= ``min_fills`` fills in EACH window and a
    computable markout at ``horizon_s`` in both."""
    key = f"markout_{horizon_s}s_bp"
    out = []
    for label in scores_w1:
        if label not in scores_w2:
            continue
        s1, s2 = scores_w1[label], scores_w2[label]
        if (s1["fills"] >= min_fills and s2["fills"] >= min_fills
                and s1[key] is not None
                and s2[key] is not None):
            out.append(label)
    return sorted(out)


def persistence(scores_w1: dict, scores_w2: dict,
                horizon_s: int = 60,
                min_fills: int = MIN_FILLS_PER_WINDOW) -> dict:
    """Spearman ρ between W1 and W2 wallet rankings at one horizon.

    Returns {"rho", "n", "labels", "w1", "w2", "verdict"} where
    verdict is PASS (ρ > 0.3, n >= 8), FAIL (ρ <= 0.3, n >= 8),
    INCONCLUSIVE (n < 8), or NO_DATA (ρ is NaN).
    """
    key = f"markout_{horizon_s}s_bp"
    labels = [
        label for label in qualifying_wallets(
            scores_w1, scores_w2, min_fills, horizon_s=horizon_s)
        if scores_w1[label][key] is not None
        and scores_w2[label][key] is not None
    ]
    w1 = [scores_w1[label][key] for label in labels]
    w2 = [scores_w2[label][key] for label in labels]
    rho = spearman(w1, w2) if labels else float("nan")
    if len(labels) < MIN_QUALIFYING_WALLETS:
        verdict = "INCONCLUSIVE"
    elif rho != rho:  # NaN
        verdict = "NO_DATA"
    elif rho > GATE_RHO:
        verdict = "PASS"
    else:
        verdict = "FAIL"
    return {"rho": rho, "n": len(labels), "labels": labels,
            "w1": w1, "w2": w2, "verdict": verdict}
