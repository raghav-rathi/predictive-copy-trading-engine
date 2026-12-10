"""Winner placebo core: sign-flip permutation + entry-time shifts.

Batch 61 falsification of the two registry winners
(day_of_week_effect, hammer). No signal logic of its own: the
runner imports the underlyings' indicators/signals and the
cascade_filter_v2 cost-model risk configs, then applies the two
placebo manipulations defined here:

(a) sign-flip permutation of closed-trade net PnLs;
(b) rigid time shifts of all four signal columns.

Gate (pre-registered in CALIBRATION.md): PASS only if the combined
sign-flip p < 0.05 AND real combined net > 95th percentile of the
random-shift placebo distribution, haircut cost model.

Paper only.
"""

import math

import numpy as np
import pandas as pd

START_MS = 1773525600000
END_MS = 1796911200000  # exclusive; last bar 2026-12-10 13:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")

N_FLIPS = 10_000
FLIP_SEED = 61001
N_RANDOM_SHIFTS = 200
SHIFT_SEED = 61002
FIXED_SHIFTS = (24, 48, 72, 168)
SHIFT_MIN, SHIFT_MAX = 1, 336  # inclusive; multiples of 168 excluded


def _profit_factor(pnls: np.ndarray) -> float:
    gross_win = float(pnls[pnls > 0].sum())
    gross_loss = float(-pnls[pnls <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def sign_flip_test(pnls, n_flips: int = N_FLIPS, seed: int = FLIP_SEED) -> dict:
    """One-sided sign-flip permutation test on closed-trade net PnLs.

    Null: each trade's sign is a fair coin (edge symmetric around
    zero). p-values use the +1 correction. Note flipping net PnL
    also flips fee drag into a gain under the null — conservative
    for a positive edge (see CALIBRATION.md).
    """
    x = np.asarray(pnls, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n == 0:
        return {"n_trades": 0, "observed_mean_usd": 0.0, "observed_total_usd": 0.0,
                "observed_pf": 0.0, "p_mean": 1.0, "p_pf": 1.0, "n_flips": n_flips,
                "flip_mean_p05": 0.0, "flip_mean_p50": 0.0, "flip_mean_p95": 0.0}
    obs_mean = float(x.mean())
    obs_pf = _profit_factor(x)
    rng = np.random.default_rng(seed)
    flip_means = np.empty(n_flips, dtype=float)
    flip_pfs = np.empty(n_flips, dtype=float)
    chunk = 1000
    for start in range(0, n_flips, chunk):
        m = min(chunk, n_flips - start)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(m, n))
        flipped = signs * x
        flip_means[start:start + m] = flipped.mean(axis=1)
        pos = np.where(flipped > 0, flipped, 0.0).sum(axis=1)
        neg = -np.where(flipped <= 0, flipped, 0.0).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            pfs = np.where(neg > 0, pos / np.where(neg > 0, neg, 1.0),
                           np.where(pos > 0, np.inf, 0.0))
        flip_pfs[start:start + m] = pfs
    return {
        "n_trades": int(n),
        "observed_mean_usd": obs_mean,
        "observed_total_usd": float(x.sum()),
        "observed_pf": float(obs_pf),
        "p_mean": float((1 + int((flip_means >= obs_mean).sum())) / (n_flips + 1)),
        "p_pf": float((1 + int((flip_pfs >= obs_pf).sum())) / (n_flips + 1)),
        "n_flips": int(n_flips),
        "flip_mean_p05": float(np.percentile(flip_means, 5)),
        "flip_mean_p50": float(np.percentile(flip_means, 50)),
        "flip_mean_p95": float(np.percentile(flip_means, 95)),
    }


def shift_signals(df: pd.DataFrame, k: int) -> pd.DataFrame:
    """Shift all four signal columns by k bars (k>0 = later).

    False-filled at the exposed edge, signals shifted past the end
    dropped, no wraparound. Preserves direction mix and entry->exit
    spacing; destroys only timing alignment with prices.
    """
    df = df.copy()
    n = len(df)
    for col in SIGNAL_COLS:
        src = df[col].fillna(False).to_numpy(bool)
        out = np.zeros(n, dtype=bool)
        if k == 0:
            out[:] = src
        elif k > 0:
            if k < n:
                out[k:] = src[:n - k]
        else:
            if -k < n:
                out[:n + k] = src[-k:]
        df[col] = out
    return df


def random_shift_draws(n_draws: int = N_RANDOM_SHIFTS, seed: int = SHIFT_SEED) -> list:
    """Seeded shifts without replacement, k in [1,336], k%168 != 0.

    Excluding multiples of 168 keeps every placebo weekday-
    misaligned for the day-of-week leg.
    """
    pool = np.array([k for k in range(SHIFT_MIN, SHIFT_MAX + 1) if k % 168 != 0])
    if n_draws > len(pool):
        raise ValueError(f"n_draws {n_draws} exceeds pool {len(pool)}")
    rng = np.random.default_rng(seed)
    return [int(k) for k in rng.choice(pool, size=n_draws, replace=False)]


def distribution_summary(values, observed: float) -> dict:
    """Placebo distribution vs the observed (real) value."""
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n": 0, "observed": float(observed)}
    below = int((v < observed).sum())
    ties = int((v == observed).sum())
    return {
        "n": int(len(v)),
        "observed": float(observed),
        "mean": float(v.mean()),
        "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
        "p05": float(np.percentile(v, 5)),
        "p25": float(np.percentile(v, 25)),
        "p50": float(np.percentile(v, 50)),
        "p75": float(np.percentile(v, 75)),
        "p95": float(np.percentile(v, 95)),
        "max": float(v.max()),
        "min": float(v.min()),
        "percentile_rank": float((below + 0.5 * ties) / len(v) * 100.0),
        "empirical_p_ge": float((1 + int((v >= observed).sum())) / (len(v) + 1)),
        "frac_placebo_positive": float((v > 0).mean()),
    }


def combine_results(pairs) -> dict:
    """Combine (timestamps, BacktestResult) pairs into one summary.

    Equity curves are summed on the union of timestamps (each run
    starts at $10k); trade stats pool all closed trades.
    """
    curves, trades_list = [], []
    for t, res in pairs:
        eq = res.equity.copy()
        eq.index = np.asarray(t)
        curves.append(eq)
        if len(res.trades):
            trades_list.append(res.trades)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    rets = summed.pct_change().fillna(0.0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(8760)) if rets.std() > 0 else 0.0
    dd = (summed - summed.cummax()) / summed.cummax()
    if trades_list:
        trades = pd.concat(trades_list, ignore_index=True)
    else:
        trades = pd.DataFrame({"net_pnl": pd.Series(dtype=float),
                               "gross_pnl": pd.Series(dtype=float),
                               "fees_usd": pd.Series(dtype=float)})
    net = trades["net_pnl"].to_numpy(float)
    n = len(net)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()) if n else 0.0,
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "sharpe": sharpe,
        "max_dd_pct": float(dd.min() * 100),
        "expectancy_usd": float(net.mean()) if n else 0.0,
        "profit_factor": _profit_factor(net),
        "end_equity": float(summed.iloc[-1]),
    }


def evaluate_gate(p_mean_combined: float, real_net: float, placebo_p95: float) -> dict:
    """Pre-registered gate: both conditions required (CALIBRATION.md)."""
    cond_p = bool(p_mean_combined < 0.05)
    cond_shift = bool(real_net > placebo_p95)
    return {
        "sign_flip_p_lt_0p05": cond_p,
        "real_net_gt_placebo_p95": cond_shift,
        "passes": bool(cond_p and cond_shift),
    }
