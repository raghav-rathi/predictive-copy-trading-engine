"""Multiple-testing correction core: adjusted p-values + best-of-N null.

Batch 62 audit of the registry winners. Inputs are the batch-61
sign-flip p-values (winner_placebo/results.json); this module supplies:

(a) expected false positives / P(>=1 false positive) at alpha=0.05 for
    a family of m trials;
(b) Bonferroni-adjusted p (rank-free, controls FWER) and
    Benjamini-Hochberg adjusted p under the BEST-CASE rank assumption
    (the observed p-values are the k smallest of the family, ranks
    1..k -- any lower rank only inflates BH q-values, so this is the
    most charitable BH reading; BH controls FDR, not FWER);
(c) the exact familywise (Sidak) probability that the minimum of m
    null p-values is <= an observed p: 1 - (1-p)^m;
(d) a seeded best-of-N null simulation: each null "strategy" is a
    random sign assignment to the pooled winners' |trade PnLs|
    (magnitudes preserved, mean zero by construction); per rep we take
    max t and max |t| over the first N null strategies (nested in N).

Gate (pre-registered in CALIBRATION.md): PASS only if the combined
Bonferroni-adjusted p < 0.05 at 678 trials. Paper only.
"""

import math

import numpy as np


def _check_p(p: float) -> float:
    p = float(p)
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"p-value out of [0, 1]: {p}")
    return p


def _check_m(m: int) -> int:
    m = int(m)
    if m < 1:
        raise ValueError(f"trial count must be >= 1: {m}")
    return m


def expected_false_positives(m: int, alpha: float = 0.05) -> float:
    """E[# false positives] among m null trials tested at level alpha."""
    return _check_m(m) * float(alpha)


def prob_at_least_one_false_positive(m: int, alpha: float = 0.05) -> float:
    """P(>= 1 false positive) among m independent null trials."""
    return float(1.0 - (1.0 - float(alpha)) ** _check_m(m))


def bonferroni_adjust(p: float, m: int) -> float:
    """Bonferroni-adjusted p-value: min(1, m * p). Rank-free, FWER."""
    return float(min(1.0, _check_m(m) * _check_p(p)))


def familywise_p(p: float, m: int) -> float:
    """P(min of m iid null p-values <= p) = 1 - (1-p)^m (Sidak form)."""
    return float(1.0 - (1.0 - _check_p(p)) ** _check_m(m))


def bh_adjust_best_case(pvalues: dict, m: int) -> dict:
    """BH-adjusted q-values assuming these are the k smallest of m.

    Ranks 1..k assigned by ascending p; q_(i) = min_{j>=i} (m/j)*p_(j),
    capped at 1 (standard BH step-up monotonicity). This is the most
    charitable BH reading: if the true ranks are lower (other trials
    had smaller p), every q here is an underestimate. BH controls the
    false discovery rate, not the familywise error rate.
    """
    m = _check_m(m)
    items = sorted(pvalues.items(), key=lambda kv: _check_p(kv[1]))
    k = len(items)
    if k > m:
        raise ValueError(f"{k} p-values cannot fit in a family of {m}")
    raw = [m / (i + 1) * float(p) for i, (_, p) in enumerate(items)]
    adj_sorted = [0.0] * k
    running = 1.0
    for i in range(k - 1, -1, -1):
        running = min(running, raw[i])
        adj_sorted[i] = min(1.0, running)
    return {label: float(adj_sorted[i]) for i, (label, _) in enumerate(items)}


def sensitivity_table(pvalues: dict, trial_counts, alpha: float = 0.05) -> list:
    """One row per trial count: FP expectations + adjusted p per label."""
    rows = []
    for m in trial_counts:
        m = _check_m(m)
        bh = bh_adjust_best_case(pvalues, m)
        rows.append({
            "trials": m,
            "alpha": float(alpha),
            "expected_false_positives": expected_false_positives(m, alpha),
            "prob_at_least_one_false_positive":
                prob_at_least_one_false_positive(m, alpha),
            "per_label": {
                label: {
                    "raw_p": float(p),
                    "bonferroni_p": bonferroni_adjust(p, m),
                    "bh_best_case_q": bh[label],
                    "familywise_sidak_p": familywise_p(p, m),
                }
                for label, p in pvalues.items()
            },
        })
    return rows


def t_stat(pnls) -> float:
    """One-sample t-statistic of trade PnLs against a zero mean."""
    x = np.asarray(pnls, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return 0.0
    sd = float(x.std(ddof=1))
    if sd == 0.0:
        return float("inf") if x.mean() > 0 else (
            float("-inf") if x.mean() < 0 else 0.0)
    return float(x.mean() / (sd / math.sqrt(n)))


def simulate_best_of_n(pnls, trial_counts, n_reps: int = 2000,
                       seed: int = 62001, observed_t: float = None) -> dict:
    """Seeded null distribution of best-of-N max t / max |t|.

    Each null strategy: random signs applied to |pnls| (the pooled
    winners' trade magnitudes), so every null strategy has the same
    trade count and magnitude distribution as the observed book and a
    true mean of zero. t is computed exactly from the signed sum:
    sum of squares is invariant under sign flips, so
    s^2 = (sum x^2 - n*mean^2) / (n-1).

    Trial counts are nested (max over the first N of max(trial_counts)
    null strategies per rep), so rows are positively correlated across
    N by construction -- stated, not hidden. Empirical p uses the +1
    correction against ``observed_t`` when given.
    """
    x = np.abs(np.asarray(pnls, dtype=float))
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        raise ValueError("need at least 2 trade PnLs for the null simulation")
    counts = sorted(_check_m(m) for m in trial_counts)
    m_max = counts[-1]
    sumsq = float((x ** 2).sum())
    rng = np.random.default_rng(seed)
    max_t = {m: np.empty(n_reps) for m in counts}
    max_abs_t = {m: np.empty(n_reps) for m in counts}
    for rep in range(n_reps):
        signs = rng.choice(np.array([-1.0, 1.0]), size=(m_max, n))
        means = (signs @ x) / n
        var = np.maximum(sumsq - n * means ** 2, 0.0) / (n - 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            tvals = np.where(var > 0, means / np.sqrt(var / n),
                             np.where(means > 0, np.inf,
                                      np.where(means < 0, -np.inf, 0.0)))
        for m in counts:
            max_t[m][rep] = tvals[:m].max()
            max_abs_t[m][rep] = np.abs(tvals[:m]).max()

    def _summ(values: np.ndarray) -> dict:
        out = {
            "mean": float(values.mean()),
            "p50": float(np.percentile(values, 50)),
            "p90": float(np.percentile(values, 90)),
            "p95": float(np.percentile(values, 95)),
            "p99": float(np.percentile(values, 99)),
            "max": float(values.max()),
        }
        if observed_t is not None:
            out["empirical_p_ge_observed"] = float(
                (1 + int((values >= observed_t).sum())) / (n_reps + 1))
        return out

    return {
        "n_trades_per_strategy": int(n),
        "n_reps": int(n_reps),
        "seed": int(seed),
        "observed_t": None if observed_t is None else float(observed_t),
        "nested_trial_counts": True,
        "by_trials": {
            str(m): {"max_t": _summ(max_t[m]),
                     "max_abs_t": _summ(max_abs_t[m])}
            for m in counts
        },
    }


def evaluate_gate(bonferroni_p_combined_at_gate_trials: float,
                  gate_alpha: float = 0.05) -> dict:
    """Pre-registered gate: combined Bonferroni p < alpha at 678 trials."""
    p = float(bonferroni_p_combined_at_gate_trials)
    return {
        "bonferroni_p_combined": p,
        "gate_alpha": float(gate_alpha),
        "passes": bool(p < gate_alpha),
    }
