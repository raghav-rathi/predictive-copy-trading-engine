"""Winner bootstrap core: iid + calendar-week block resampling.

Batch 63 inference audit of the two registry winners
(day_of_week_effect, hammer). No signal logic of its own: the
runner imports the underlyings' indicators/signals and the
cascade_filter_v2 cost-model risk configs, runs the baseline
book under maker-haircut 9bp RT costs, and resamples the pooled
closed-trade net PnLs two ways:

(a) iid bootstrap — n trades with replacement, percentile CIs
    for expectancy and net, P(expectancy <= 0);
(b) block bootstrap — whole UTC calendar weeks of entry
    resampled with replacement, preserving within-week
    dependence across coins/underlyings.

Gate (pre-registered in CALIBRATION.md): PASS only if the lower
bound of the 95% iid percentile CI for expectancy is > $0.
Bootstrap does not fix selection (batch 62 Bonferroni
p = 0.7457) — see CALIBRATION.md caveats.

Paper only. Deterministic seeds; no network.
"""

import numpy as np
import pandas as pd

START_MS = 1773525600000
END_MS = 1797084000000  # exclusive; 2026-12-12 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")

N_IID_DRAWS = 20_000
IID_SEED = 63001
N_BLOCK_DRAWS = 10_000
BLOCK_SEED = 63002
WEEK_MS = 7 * 24 * 3600 * 1000


def _profit_factor(pnls: np.ndarray) -> float:
    gross_win = float(pnls[pnls > 0].sum())
    gross_loss = float(-pnls[pnls <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def observed_stats(pnls) -> dict:
    """Point-estimate summary of a closed-trade PnL sample."""
    x = np.asarray(pnls, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return {"n_trades": 0, "net_usd": 0.0, "expectancy_usd": 0.0,
                "sd_usd": 0.0, "median_usd": 0.0, "win_rate": 0.0,
                "profit_factor": 0.0, "best_usd": 0.0, "worst_usd": 0.0}
    return {
        "n_trades": int(n),
        "net_usd": float(x.sum()),
        "expectancy_usd": float(x.mean()),
        "sd_usd": float(x.std(ddof=1)) if n > 1 else 0.0,
        "median_usd": float(np.median(x)),
        "win_rate": float((x > 0).mean()),
        "profit_factor": _profit_factor(x),
        "best_usd": float(x.max()),
        "worst_usd": float(x.min()),
    }


def _summarize_draws(means: np.ndarray, nets: np.ndarray,
                     n_draws: int, seed: int) -> dict:
    """Percentile CIs + tail probability from bootstrap draw arrays."""
    def ci(values, lo, hi):
        return [float(np.percentile(values, lo)),
                float(np.percentile(values, hi))]

    return {
        "n_draws": int(n_draws),
        "seed": int(seed),
        "expectancy_ci95_usd": ci(means, 2.5, 97.5),
        "expectancy_ci90_usd": ci(means, 5, 95),
        "net_ci95_usd": ci(nets, 2.5, 97.5),
        "net_ci90_usd": ci(nets, 5, 95),
        "expectancy_se_usd": float(means.std(ddof=1)) if len(means) > 1 else 0.0,
        "net_se_usd": float(nets.std(ddof=1)) if len(nets) > 1 else 0.0,
        "p_expectancy_le_0": float((means <= 0).mean()),
        "p_net_le_0": float((nets <= 0).mean()),
        "draw_mean_expectancy_usd": float(means.mean()),
        "draw_median_expectancy_usd": float(np.median(means)),
    }


def iid_bootstrap(pnls, n_draws: int = N_IID_DRAWS,
                  seed: int = IID_SEED) -> dict:
    """Resample n trades with replacement; percentile CIs.

    Net per draw is mean x n (n fixed), so the net CI is the
    expectancy CI scaled — reported anyway because net is the
    number the ledger gates on.
    """
    x = np.asarray(pnls, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        raise ValueError("iid_bootstrap needs at least one trade")
    rng = np.random.default_rng(seed)
    means = np.empty(n_draws, dtype=float)
    chunk = 1000
    for start in range(0, n_draws, chunk):
        m = min(chunk, n_draws - start)
        idx = rng.integers(0, n, size=(m, n))
        means[start:start + m] = x[idx].mean(axis=1)
    return _summarize_draws(means, means * n, n_draws, seed)


def week_floor_ms(entry_t_ms) -> np.ndarray:
    """UTC Monday 00:00 floor (ms) for each entry timestamp.

    Epoch day 0 (1970-01-01) was a Thursday, so Monday-aligned
    weeks start at day offset -3 mod 7; computed in integer ms
    to avoid timezone/DST involvement entirely.
    """
    t = np.asarray(entry_t_ms, dtype=np.int64)
    day_ms = 24 * 3600 * 1000
    days = t // day_ms
    monday = days - ((days + 3) % 7)
    return monday * day_ms


def block_bootstrap(pnls, entry_t_ms, n_draws: int = N_BLOCK_DRAWS,
                    seed: int = BLOCK_SEED) -> dict:
    """Resample whole calendar weeks of entry with replacement.

    Draws as many weeks as observed; resampled trade count (and
    therefore net) varies per draw. Expectancy is the mean over
    the resampled trades. Preserves within-week dependence;
    weeks themselves are treated as exchangeable.
    """
    x = np.asarray(pnls, dtype=float)
    t = np.asarray(entry_t_ms, dtype=np.int64)
    keep = np.isfinite(x)
    x, t = x[keep], t[keep]
    if len(x) == 0:
        raise ValueError("block_bootstrap needs at least one trade")
    weeks = week_floor_ms(t)
    blocks = [x[weeks == w] for w in np.unique(weeks)]
    n_weeks = len(blocks)
    block_sums = np.array([b.sum() for b in blocks])
    block_counts = np.array([len(b) for b in blocks], dtype=float)
    rng = np.random.default_rng(seed)
    means = np.empty(n_draws, dtype=float)
    nets = np.empty(n_draws, dtype=float)
    chunk = 1000
    for start in range(0, n_draws, chunk):
        m = min(chunk, n_draws - start)
        idx = rng.integers(0, n_weeks, size=(m, n_weeks))
        nets[start:start + m] = block_sums[idx].sum(axis=1)
        counts = block_counts[idx].sum(axis=1)
        means[start:start + m] = nets[start:start + m] / counts
    out = _summarize_draws(means, nets, n_draws, seed)
    out["n_weeks"] = int(n_weeks)
    out["trades_per_week_mean"] = float(block_counts.mean())
    out["trades_per_week_min"] = int(block_counts.min())
    out["trades_per_week_max"] = int(block_counts.max())
    return out


def evaluate_gate(iid_result: dict) -> dict:
    """Pre-registered gate: 95% iid CI lower bound > $0 (CALIBRATION.md)."""
    lo, hi = iid_result["expectancy_ci95_usd"]
    return {
        "expectancy_ci95_lower_usd": float(lo),
        "expectancy_ci95_upper_usd": float(hi),
        "ci95_lower_gt_0": bool(lo > 0),
        "p_expectancy_le_0": float(iid_result["p_expectancy_le_0"]),
        "passes": bool(lo > 0),
    }
