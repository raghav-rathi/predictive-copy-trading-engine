"""Forward recovery power of the pooled winner book (batch 76).

Forward OOS stands at cum -$1,077.55, n=15 (PF 0.22) with a
proposed falsification threshold at n=20. This diagnostic asks,
under the in-sample hypothesis (future trades iid from the pooled
dow+hammer per-trade net PnL distribution): P(cumulative forward
net > 0 by n=20/30/50), the average $/trade required to break
even by each horizon, and the power of a fresh n=30 sample to
detect expectancy > 0. Bootstrap, seeded, 50,000 paths.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_forward_power import risk as R

__all__ = ["analyze", "summary_lines", "bootstrap_recovery",
           "required_avg_usd", "detection_power"]


def required_avg_usd(horizon: int,
                     start_n: int = R.FORWARD_START_N,
                     start_cum: float = R.FORWARD_START_CUM_USD) -> float:
    """Average net $/trade over the next (horizon-start_n) trades
    needed for cumulative forward net to reach exactly 0."""
    if horizon <= start_n:
        raise ValueError("horizon must exceed start_n")
    return -start_cum / (horizon - start_n)


def bootstrap_recovery(x: np.ndarray,
                       horizons=R.HORIZONS,
                       start_n: int = R.FORWARD_START_N,
                       start_cum: float = R.FORWARD_START_CUM_USD,
                       n_paths: int = R.N_PATHS,
                       seed: int = R.BOOTSTRAP_SEED) -> dict:
    """Seeded iid bootstrap of forward cumulative net per horizon."""
    x = np.asarray(x, dtype=float)
    if not len(x):
        return {"paths": 0, "horizons": {}}
    max_add = max(horizons) - start_n
    rng = np.random.default_rng(seed)
    draws = rng.choice(x, size=(n_paths, max_add), replace=True)
    cum_path = start_cum + np.cumsum(draws, axis=1)
    out = {"paths": int(n_paths), "seed": int(seed), "horizons": {}}
    for h in horizons:
        col = cum_path[:, h - start_n - 1]
        out["horizons"][str(h)] = {
            "additional_trades": int(h - start_n),
            "p_recover_cum_positive": float((col > 0).mean()),
            "mean_cum_usd": float(col.mean()),
            "median_cum_usd": float(np.median(col)),
            "q05_cum_usd": float(np.quantile(col, 0.05)),
            "q25_cum_usd": float(np.quantile(col, 0.25)),
            "q75_cum_usd": float(np.quantile(col, 0.75)),
            "q95_cum_usd": float(np.quantile(col, 0.95)),
            "required_avg_usd_per_trade": required_avg_usd(
                h, start_n, start_cum),
        }
    out["p_ever_positive_by_max_horizon"] = float(
        (cum_path.max(axis=1) > 0).mean())
    return out


def detection_power(x: np.ndarray, n: int = 30,
                    n_paths: int = R.N_PATHS,
                    seed: int = R.BOOTSTRAP_SEED) -> dict:
    """Power of a fresh n-trade sample drawn from x to detect
    expectancy > 0: P(sample mean > 0) and P(one-sided t-stat
    exceeds the df=n-1, alpha=0.05 critical value)."""
    x = np.asarray(x, dtype=float)
    if not len(x) or n < 2:
        return {"n": int(n), "p_mean_positive": None, "p_t_detect": None}
    rng = np.random.default_rng(seed + 1)
    draws = rng.choice(x, size=(n_paths, n), replace=True)
    means = draws.mean(axis=1)
    sds = draws.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t_stats = np.where(sds > 0, means / (sds / np.sqrt(n)), 0.0)
    return {"n": int(n), "paths": int(n_paths),
            "p_mean_positive": float((means > 0).mean()),
            "p_t_detect": float((t_stats > R.T_CRIT_DF29_5PCT).mean()),
            "t_crit": R.T_CRIT_DF29_5PCT}


def _dist_stats(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    return {"trades": n,
            "net_pnl_usd": float(x.sum()) if n else 0.0,
            "expectancy_usd": float(x.mean()) if n else 0.0,
            "sd_usd": float(x.std(ddof=1)) if n > 1 else 0.0,
            "win_rate": float((x > 0).mean()) if n else 0.0,
            "median_usd": float(np.median(x)) if n else 0.0}


def analyze(trades: pd.DataFrame) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    boot = bootstrap_recovery(x)
    out = {"trades": n,
           "forward_start": {"n": R.FORWARD_START_N,
                             "cum_net_usd": R.FORWARD_START_CUM_USD},
           "pooled": _dist_stats(x),
           "by_underlying": {},
           "bootstrap": boot,
           "power_n30": detection_power(x, n=30)}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _dist_stats(
                g["net_pnl"].to_numpy(float))
    p30 = boot.get("horizons", {}).get(str(R.GATE_HORIZON), {}).get(
        "p_recover_cum_positive")
    passes = bool(n >= R.GATE_MIN_TRADES and p30 is not None
                  and p30 >= R.GATE_MIN_P_RECOVER)
    out["gate"] = {"p_recover_by_n30": p30,
                   "gate_horizon": R.GATE_HORIZON,
                   "gate_min_p_recover": R.GATE_MIN_P_RECOVER,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"FORWARD_POWER pooled n={p['trades']} "
             f"net=${p['net_pnl_usd']:.2f} exp=${p['expectancy_usd']:.2f} "
             f"sd=${p['sd_usd']:.2f} median=${p['median_usd']:.2f}"]
    for h in sorted(a["bootstrap"].get("horizons", {}), key=int):
        b = a["bootstrap"]["horizons"][h]
        lines.append(
            f"  by n={h}: P(recover)={b['p_recover_cum_positive']:.3f} "
            f"medianCum=${b['median_cum_usd']:.2f} "
            f"q05=${b['q05_cum_usd']:.2f} q95=${b['q95_cum_usd']:.2f} "
            f"reqAvg=${b['required_avg_usd_per_trade']:.2f}/trade")
    pw = a["power_n30"]
    if pw.get("p_mean_positive") is not None:
        lines.append(f"  power n=30: P(mean>0)={pw['p_mean_positive']:.3f} "
                     f"P(t-detect)={pw['p_t_detect']:.3f}")
    return lines
