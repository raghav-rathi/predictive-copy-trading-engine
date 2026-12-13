"""Serial-independence core for the dow+hammer pooled book (batch 64).

Question: ordered by exit time, are the pooled winners' trade
outcomes serially independent, or is there streak structure a
streak-chasing/fading overlay could exploit (or that inflates the
effective sample size behind the pooled expectancy)?

Statistics (pre-registered in CALIBRATION.md):
  * Wald-Wolfowitz runs test on win/loss signs (win = net > 0),
    normal approximation, no continuity correction;
  * lag-1 autocorrelation of net PnL;
  * longest win/loss streaks vs a seeded permutation null
    (shuffling the sign sequence, 2000 draws by default);
  * mean net PnL after a win vs after a loss.

Gate (haircut model): PASS (no exploitable serial dependence)
only if runs-test |z| < 1.96 AND |lag-1 autocorrelation| < 0.15.

One pooled trade set ordered once — diagnostic only, never
double-counted. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

__all__ = ["order_trades", "runs_test", "lag1_autocorr",
           "longest_streaks", "streak_permutation", "conditional_pnl",
           "analyze", "evaluate_gate"]

N_PERMUTATIONS = 2000
PERMUTATION_SEED = 64002
RUNS_Z_MAX = 1.96
LAG1_ABS_MAX = 0.15


def order_trades(trades: pd.DataFrame) -> pd.DataFrame:
    """Order pooled trades by exit time (deterministic tie-breaks)."""
    for col in ("exit_t", "net_pnl"):
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")
    keys = ["exit_t"]
    for col in ("entry_t", "underlying", "coin"):
        if col in trades.columns:
            keys.append(col)
    return trades.sort_values(keys, kind="mergesort").reset_index(drop=True)


def _signs(pnls) -> np.ndarray:
    return np.asarray(pnls, dtype=float) > 0


def runs_test(pnls) -> dict:
    """Wald-Wolfowitz runs test on win/loss signs.

    z = (R - mu) / sigma with mu = 2*n1*n2/n + 1 and
    var = 2*n1*n2*(2*n1*n2 - n) / (n^2 * (n - 1)); no continuity
    correction. Degenerate inputs (all wins / all losses / n < 2)
    return z = 0.0 with degenerate=True so the gate leg is decided
    by the autocorrelation leg and the flag is visible in results.
    """
    signs = _signs(pnls)
    n = len(signs)
    n1 = int(signs.sum())
    n2 = n - n1
    runs = int(1 + np.sum(signs[1:] != signs[:-1])) if n else 0
    base = {"n_trades": int(n), "n_wins": n1, "n_losses": int(n2),
            "runs": runs}
    if n < 2 or n1 == 0 or n2 == 0:
        return {**base, "expected_runs": float(runs), "z": 0.0,
                "p_two_sided": 1.0, "degenerate": True}
    mu = 2.0 * n1 * n2 / n + 1.0
    var = (2.0 * n1 * n2 * (2.0 * n1 * n2 - n)) / (n * n * (n - 1.0))
    z = (runs - mu) / math.sqrt(var) if var > 0 else 0.0
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {**base, "expected_runs": float(mu), "z": float(z),
            "p_two_sided": float(p), "degenerate": False}


def lag1_autocorr(pnls) -> float:
    """Lag-1 autocorrelation of net PnL (Pearson, paired series)."""
    x = np.asarray(pnls, dtype=float)
    if len(x) < 3 or np.std(x[:-1]) == 0 or np.std(x[1:]) == 0:
        return 0.0
    return float(np.corrcoef(x[:-1], x[1:])[0, 1])


def longest_streaks(pnls) -> dict:
    """Longest consecutive win and loss streaks in exit-time order."""
    signs = _signs(pnls)
    best_win = best_loss = cur_win = cur_loss = 0
    for s in signs:
        if s:
            cur_win += 1
            cur_loss = 0
        else:
            cur_loss += 1
            cur_win = 0
        best_win = max(best_win, cur_win)
        best_loss = max(best_loss, cur_loss)
    return {"longest_win_streak": int(best_win),
            "longest_loss_streak": int(best_loss)}


def _longest_run(signs: np.ndarray, value: bool) -> int:
    best = cur = 0
    for s in signs:
        cur = cur + 1 if s == value else 0
        if cur > best:
            best = cur
    return best


def streak_permutation(pnls, n_permutations: int = N_PERMUTATIONS,
                       seed: int = PERMUTATION_SEED) -> dict:
    """Streak lengths vs iid null: shuffle signs, seeded.

    Reports permutation mean / p95 of the longest win and loss
    streaks and P(permuted longest >= observed) with +1 correction.
    """
    signs = _signs(pnls)
    obs = longest_streaks(pnls)
    if len(signs) == 0 or n_permutations <= 0:
        return {**obs, "n_permutations": int(n_permutations),
                "seed": int(seed),
                "perm_mean_longest_win": 0.0, "perm_p95_longest_win": 0.0,
                "p_win_streak_ge_observed": 1.0,
                "perm_mean_longest_loss": 0.0, "perm_p95_longest_loss": 0.0,
                "p_loss_streak_ge_observed": 1.0}
    rng = np.random.default_rng(seed)
    win_max = np.empty(n_permutations, dtype=int)
    loss_max = np.empty(n_permutations, dtype=int)
    for i in range(n_permutations):
        shuffled = rng.permutation(signs)
        win_max[i] = _longest_run(shuffled, True)
        loss_max[i] = _longest_run(shuffled, False)
    return {
        **obs,
        "n_permutations": int(n_permutations),
        "seed": int(seed),
        "perm_mean_longest_win": float(win_max.mean()),
        "perm_p95_longest_win": float(np.percentile(win_max, 95)),
        "p_win_streak_ge_observed": float(
            (1 + np.sum(win_max >= obs["longest_win_streak"]))
            / (n_permutations + 1)),
        "perm_mean_longest_loss": float(loss_max.mean()),
        "perm_p95_longest_loss": float(np.percentile(loss_max, 95)),
        "p_loss_streak_ge_observed": float(
            (1 + np.sum(loss_max >= obs["longest_loss_streak"]))
            / (n_permutations + 1)),
    }


def conditional_pnl(pnls) -> dict:
    """Mean net PnL of the trade after a win vs after a loss."""
    x = np.asarray(pnls, dtype=float)
    if len(x) < 2:
        return {"after_win_trades": 0, "after_win_mean_net_usd": 0.0,
                "after_win_win_rate": 0.0, "after_loss_trades": 0,
                "after_loss_mean_net_usd": 0.0, "after_loss_win_rate": 0.0}
    prev_win = x[:-1] > 0
    nxt = x[1:]
    out = {}
    for label, mask in (("after_win", prev_win), ("after_loss", ~prev_win)):
        sel = nxt[mask]
        out[f"{label}_trades"] = int(len(sel))
        out[f"{label}_mean_net_usd"] = float(sel.mean()) if len(sel) else 0.0
        out[f"{label}_win_rate"] = float((sel > 0).mean()) if len(sel) else 0.0
    return out


def analyze(pnls, n_permutations: int = N_PERMUTATIONS,
            seed: int = PERMUTATION_SEED) -> dict:
    """All serial-dependence stats for an exit-time-ordered PnL list."""
    x = np.asarray(pnls, dtype=float)
    return {
        "n_trades": int(len(x)),
        "net_pnl_usd": float(x.sum()) if len(x) else 0.0,
        "expectancy_usd": float(x.mean()) if len(x) else 0.0,
        "win_rate": float((x > 0).mean()) if len(x) else 0.0,
        "runs_test": runs_test(x),
        "lag1_autocorr": lag1_autocorr(x),
        "streaks": streak_permutation(x, n_permutations, seed),
        "conditional": conditional_pnl(x),
    }


def evaluate_gate(analysis: dict) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    PASS only if runs-test |z| < 1.96 AND |lag-1 autocorr| < 0.15.
    Fails closed on an empty trade set.
    """
    z = analysis["runs_test"]["z"]
    lag1 = analysis["lag1_autocorr"]
    cond_runs = bool(analysis["n_trades"] > 0 and abs(z) < RUNS_Z_MAX)
    cond_lag1 = bool(analysis["n_trades"] > 0 and abs(lag1) < LAG1_ABS_MAX)
    return {
        "runs_z": float(z),
        "runs_z_abs_max": RUNS_Z_MAX,
        "runs_ok": cond_runs,
        "lag1_autocorr": float(lag1),
        "lag1_abs_max": LAG1_ABS_MAX,
        "lag1_ok": cond_lag1,
        "passes": bool(cond_runs and cond_lag1),
    }
