"""Funding level regimes for carry (batch 71).

Does a high trailing funding level predict high future
funding (a persistence premium a carry holder can size into)
or mean-reversion (rich funding is about to vanish)? Sampled
daily: trailing-7d mean funding vs next-7d realised funding,
bucketed into causal expanding quintiles. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_level_regimes import risk as R
from strategies.carry_funding_level_regimes.funding_loader import load_aligned

__all__ = ["regime_samples", "analyze_series", "run_audit",
           "summary_lines"]


def _apr(rate):
    return float(rate * R.HOURS_PER_YEAR * 100.0)


def regime_samples(t_ms, rates):
    """(trailing_apr, forward_apr) sampled every STRIDE hours.

    At hour i: trailing = mean of r[i-168:i] (strictly past),
    forward = mean of r[i:i+168]. Requires exact hourly
    contiguity across both spans (no gaps), so no stale or
    skipped hours leak in. No lookahead in either leg.
    """
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    w = R.WINDOW_HOURS
    c = np.concatenate([[0.0], np.cumsum(r)])
    trail, fwd = [], []
    for i in range(w, len(r) - w + 1, R.STRIDE_HOURS):
        if t[i - 1] - t[i - w] != (w - 1) * R.HOUR_MS:
            continue
        if t[i + w - 1] - t[i] != (w - 1) * R.HOUR_MS:
            continue
        if t[i] - t[i - 1] != R.HOUR_MS:
            continue
        trail.append((c[i] - c[i - w]) / w)
        fwd.append((c[i + w] - c[i]) / w)
    return np.asarray(trail), np.asarray(fwd)


def expanding_quintiles(x, min_history=R.MIN_HISTORY):
    """Causal quintile (0..4) of each x vs strictly prior x.

    Rank = share of prior values <= x; quintile = min(4,
    int(5*rank)). First min_history points get -1 (unassigned)
    so early ranks are not noise. No future data in cutoffs.
    """
    x = np.asarray(x, dtype=float)
    q = np.full(len(x), -1, dtype=int)
    for i in range(len(x)):
        if i < min_history:
            continue
        rank = float((x[:i] <= x[i]).mean())
        q[i] = min(4, int(5 * rank))
    return q


def analyze_series(label, t_ms, rates):
    trail, fwd = regime_samples(t_ms, rates)
    q = expanding_quintiles(trail)
    quintiles = []
    for k in range(5):
        m = q == k
        quintiles.append({
            "quintile": k + 1,
            "samples": int(m.sum()),
            "trailing_apr_pct":
                _apr(trail[m].mean()) if m.any() else 0.0,
            "forward_apr_pct":
                _apr(fwd[m].mean()) if m.any() else 0.0,
            "forward_apr_median_pct":
                _apr(np.median(fwd[m])) if m.any() else 0.0,
            "forward_negative_share":
                float((fwd[m] < 0).mean()) if m.any() else 0.0,
        })
    f = [x["forward_apr_pct"] for x in quintiles]
    # Spearman of quintile index vs forward means (monotonicity).
    if len(set(f)) > 1:
        ranks = np.argsort(np.argsort(f)).astype(float)
        spear = float(np.corrcoef(np.arange(5.0), ranks)[0, 1])
    else:
        spear = 0.0
    return {
        "label": label,
        "samples_total": int(len(trail)),
        "samples_assigned": int((q >= 0).sum()),
        "quintiles": quintiles,
        "q5_minus_q1_forward_apr_pp": f[4] - f[0],
        "monotone_nondecreasing":
            bool(all(f[i] <= f[i + 1] for i in range(4))),
        "quintile_spearman": spear,
        "trail_fwd_corr":
            float(np.corrcoef(trail, fwd)[0, 1])
            if len(trail) > 2 and trail.std() and fwd.std()
            else 0.0,
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, t, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket = analyze_series("BASKET", t, rates.mean(axis=1))
    f = [x["forward_apr_pct"] for x in basket["quintiles"]]
    gate = {"basket_q5_minus_q1_forward_apr_pp":
                basket["q5_minus_q1_forward_apr_pp"],
            "min_q5_minus_q1_pp": R.GATE_MIN_Q5_Q1_SPREAD_PP,
            "basket_q5_gt_q3_gt_q1": bool(f[4] > f[2] > f[0]),
            "passes": bool(
                basket["q5_minus_q1_forward_apr_pp"]
                >= R.GATE_MIN_Q5_Q1_SPREAD_PP
                and f[4] > f[2] > f[0])}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        qs = " ".join(
            f"Q{x['quintile']}:trail{x['trailing_apr_pct']:.1f}"
            f"->fwd{x['forward_apr_pct']:.1f}(n{x['samples']})"
            for x in a["quintiles"])
        lines.append(
            f"REGIME {label}: {qs} "
            f"Q5-Q1={a['q5_minus_q1_forward_apr_pp']:.2f}pp "
            f"spearman={a['quintile_spearman']:.2f} "
            f"corr={a['trail_fwd_corr']:.3f}")
    return lines
