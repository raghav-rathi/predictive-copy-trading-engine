"""Kelly position sizing from winner trade returns (batch 62).

Diagnostic only, NOT double-counted as a strategy: no signals of its
own. Inputs are the closed trades of the two registry winners
(day_of_week_effect, hammer) x BTC/ETH/HYPE under the maker-haircut
9bp RT cost model. Per-trade return r_i = net_pnl / $10,000 (the
per-coin book capital), pooled and ordered chronologically by exit
time. A size multiplier s compounds wealth as prod(1 + s * r_i);
s = 1.0 is current size. Kelly f* is therefore a multiplier on
current size, not a fraction of bankroll in the textbook sense.

Caveats (see CALIBRATION.md): inputs are in-sample and
selection-biased (winners picked from ~650 strategies on overlapping
data); trades overlap in time across the 6 books, so sequential
compounding overstates achievable growth and vol; linear scaling
ignores leverage caps, market impact and the harness's own
equity-linked sizing. Paper only.
"""

import math

import numpy as np

START_MS = 1773525600000
END_MS = 1796997600000  # exclusive; 2026-12-11 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
BOOK_CAPITAL_USD = 10_000.0
N_BOOTSTRAP = 5000
BOOTSTRAP_SEED = 62001
RUIN_DD = 0.30
SIZE_MULTIPLES = (0.25, 0.5, 1.0)
VOL_TARGET_ANN = 0.10


def kelly_mean_var(returns) -> float:
    """Gaussian Kelly approx f* = mean / var (multiplier on current size)."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return 0.0
    var = float(r.var(ddof=1))
    return float(r.mean() / var) if var > 0 else 0.0


def kelly_empirical(returns, n_grid: int = 20001) -> float:
    """f maximizing mean log(1 + f r) over a grid, f >= 0.

    Grid upper bound keeps 1 + f * min(r) > 0 (no certain ruin) and
    caps at 50x current size. Returns 0 if mean return <= 0.
    """
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) == 0 or r.mean() <= 0:
        return 0.0
    worst = float(r.min())
    hi = 50.0 if worst >= 0 else min(50.0, 0.999 / abs(worst))
    grid = np.linspace(0.0, hi, n_grid)
    # mean log growth per grid point, chunked to bound memory
    best_f, best_g = 0.0, 0.0
    for start in range(0, n_grid, 2000):
        g = grid[start:start + 2000]
        growth = np.log1p(np.outer(g, r)).mean(axis=1)
        i = int(np.argmax(growth))
        if growth[i] > best_g:
            best_g, best_f = float(growth[i]), float(g[i])
    return best_f


def log_growth(returns, f: float) -> float:
    """Mean per-trade log growth at size multiplier f (-inf if ruinous)."""
    r = np.asarray(returns, dtype=float)
    x = 1.0 + f * r
    if len(r) == 0 or (x <= 0).any():
        return float("-inf")
    return float(np.log(x).mean())


def bootstrap(returns, sizes, n_paths: int = N_BOOTSTRAP,
              seed: int = BOOTSTRAP_SEED, ruin_dd: float = RUIN_DD) -> dict:
    """Seeded bootstrap: resample trades with replacement, compound.

    Each path draws len(returns) trades. Ruin = running drawdown
    from the path's wealth peak exceeds ruin_dd at any point.
    Returns {size_label: stats} keyed by the sizes dict keys.
    """
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_paths, n)) if n else np.zeros((n_paths, 0), int)
    sampled = r[idx] if n else np.zeros((n_paths, 0))
    out = {}
    for label, s in sizes.items():
        steps = 1.0 + s * sampled
        ruined_step = (steps <= 0).any(axis=1) if n else np.zeros(n_paths, bool)
        wealth = np.cumprod(np.where(steps <= 0, 0.0, steps), axis=1) if n \
            else np.ones((n_paths, 1))
        peak = np.maximum.accumulate(
            np.hstack([np.ones((n_paths, 1)), wealth]), axis=1)[:, 1:] if n \
            else np.ones((n_paths, 1))
        dd = 1.0 - wealth / peak
        max_dd = dd.max(axis=1) if n else np.zeros(n_paths)
        terminal = wealth[:, -1] if n else np.ones(n_paths)
        out[label] = {
            "size_multiplier": float(s),
            "median_terminal_growth": float(np.median(terminal)),
            "p05_terminal_growth": float(np.percentile(terminal, 5)),
            "p95_terminal_growth": float(np.percentile(terminal, 95)),
            "prob_terminal_below_start": float((terminal < 1.0).mean()),
            "median_max_dd": float(np.median(max_dd)),
            "p95_max_dd": float(np.percentile(max_dd, 95)),
            "ruin_prob_dd_gt_30pct": float(((max_dd > ruin_dd) | ruined_step).mean()),
        }
    return out


def vol_target_size(returns, window_years: float,
                    target_ann_vol: float = VOL_TARGET_ANN) -> dict:
    """Size multiplier hitting target annualized vol.

    Annualized vol at s=1 = sd(r) * sqrt(trades per year), trades
    per year = n / window_years. Sequential-compounding caveat
    applies (overlapping books inflate this).
    """
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    sd = float(r.std(ddof=1)) if n > 1 else 0.0
    tpy = n / window_years if window_years > 0 else 0.0
    ann_vol = sd * math.sqrt(tpy) if tpy > 0 else 0.0
    return {
        "per_trade_sd": sd,
        "trades_per_year": float(tpy),
        "ann_vol_at_current_size": float(ann_vol),
        "target_ann_vol": float(target_ann_vol),
        "size_multiplier_for_target": float(target_ann_vol / ann_vol) if ann_vol > 0 else 0.0,
    }


def evaluate_gate(half_kelly_ruin_prob: float,
                  half_kelly_median_growth: float,
                  current_median_growth: float) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required."""
    cond_ruin = bool(half_kelly_ruin_prob < 0.01)
    cond_growth = bool(half_kelly_median_growth > current_median_growth)
    return {
        "half_kelly_ruin_prob_lt_1pct": cond_ruin,
        "half_kelly_median_growth_gt_current": cond_growth,
        "passes": bool(cond_ruin and cond_growth),
    }
