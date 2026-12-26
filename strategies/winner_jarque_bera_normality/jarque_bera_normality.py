"""Distributional shape / Jarque-Bera normality of the pooled
winner book (batch 77).

Mean, sd, skewness, excess kurtosis, Jarque-Bera statistic and
p-value (chi-square df=2 survival = exp(-JB/2)) of pooled
dow+hammer per-trade net PnL, Hill tail-index estimates for
gains and losses separately (k = top 10% order statistics), and
the share of net PnL from trades beyond +/-2 sigma.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_jarque_bera_normality import risk as R

__all__ = ["analyze", "summary_lines", "moments_jb", "hill_tail",
           "beyond_sigma_share"]


def moments_jb(x: np.ndarray) -> dict:
    """Population central moments, skew, excess kurtosis, and the
    Jarque-Bera statistic with chi-square(df=2) p-value."""
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    if n == 0:
        return {"trades": 0, "mean_usd": 0.0, "sd_usd": 0.0,
                "skewness": None, "excess_kurtosis": None,
                "jarque_bera": None, "jb_p_value": None}
    mean = float(x.mean())
    d = x - mean
    m2 = float((d ** 2).mean())
    sd = math.sqrt(m2)
    if m2 == 0.0:
        # Degenerate constant sample: no shape to test.
        return {"trades": n, "mean_usd": mean, "sd_usd": 0.0,
                "skewness": 0.0, "excess_kurtosis": 0.0,
                "jarque_bera": 0.0, "jb_p_value": 1.0}
    m3 = float((d ** 3).mean())
    m4 = float((d ** 4).mean())
    skew = m3 / m2 ** 1.5
    excess_kurt = m4 / m2 ** 2 - 3.0
    jb = n / 6.0 * (skew ** 2 + excess_kurt ** 2 / 4.0)
    return {"trades": n, "mean_usd": mean, "sd_usd": sd,
            "skewness": float(skew),
            "excess_kurtosis": float(excess_kurt),
            "jarque_bera": float(jb),
            "jb_p_value": float(math.exp(-jb / 2.0))}


def hill_tail(values: np.ndarray,
              tail_fraction: float = R.HILL_TAIL_FRACTION) -> dict:
    """Hill tail-index estimator on positive magnitudes.

    k = floor(tail_fraction * m) top order statistics of the m
    values; alpha_hat = k / sum_{i=1..k} log(y_(i)/y_(k+1)),
    y sorted descending. Smaller alpha = heavier tail."""
    y = np.sort(np.asarray(values, dtype=float))[::-1]
    y = y[y > 0]
    m = int(len(y))
    k = int(math.floor(tail_fraction * m))
    out = {"tail_values": m, "k": k, "threshold_usd": None,
           "hill_alpha": None, "hill_gamma": None}
    if m < 2 or k < 1 or k >= m:
        return out
    threshold = float(y[k])  # (k+1)-th largest
    if threshold <= 0:
        return out
    log_excess = np.log(y[:k] / threshold)
    gamma = float(log_excess.mean())
    out["threshold_usd"] = threshold
    out["hill_gamma"] = gamma
    out["hill_alpha"] = float(1.0 / gamma) if gamma > 0 else None
    return out


def beyond_sigma_share(x: np.ndarray,
                       sigmas: float = R.TAIL_SIGMAS) -> dict:
    """Share of total net PnL from trades beyond mean +/- sigmas
    population sd, split by side."""
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    net = float(x.sum()) if n else 0.0
    out = {"sigmas": float(sigmas), "net_pnl_usd": net,
           "upper_threshold_usd": None, "lower_threshold_usd": None,
           "n_above": 0, "n_below": 0,
           "sum_above_usd": 0.0, "sum_below_usd": 0.0,
           "share_of_net_above": None, "share_of_net_below": None,
           "share_of_net_beyond": None}
    if n == 0:
        return out
    mean = float(x.mean())
    sd = float(x.std(ddof=0))
    hi, lo = mean + sigmas * sd, mean - sigmas * sd
    above, below = x[x > hi], x[x < lo]
    out.update({"upper_threshold_usd": hi, "lower_threshold_usd": lo,
                "n_above": int(len(above)), "n_below": int(len(below)),
                "sum_above_usd": float(above.sum()),
                "sum_below_usd": float(below.sum())})
    if net != 0.0:
        out["share_of_net_above"] = float(above.sum() / net)
        out["share_of_net_below"] = float(below.sum() / net)
        out["share_of_net_beyond"] = float(
            (above.sum() + below.sum()) / net)
    return out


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
    shape = moments_jb(x)
    out = {"trades": n,
           "pooled": _dist_stats(x),
           "by_underlying": {},
           "shape": shape,
           "hill_gains": hill_tail(x[x > 0]) if n else hill_tail(x),
           "hill_losses": hill_tail(-x[x < 0]) if n else hill_tail(x),
           "beyond_2sigma": beyond_sigma_share(x)}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _dist_stats(
                g["net_pnl"].to_numpy(float))
    p = shape.get("jb_p_value")
    passes = bool(n >= R.GATE_MIN_TRADES and p is not None
                  and p > R.GATE_MIN_JB_P_VALUE)
    out["gate"] = {"jb_p_value": p,
                   "jarque_bera": shape.get("jarque_bera"),
                   "gate_min_jb_p_value": R.GATE_MIN_JB_P_VALUE,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    p, s = a["pooled"], a["shape"]
    lines = [f"JB pooled n={p['trades']} "
             f"net=${p['net_pnl_usd']:.2f} exp=${p['expectancy_usd']:.2f} "
             f"sd=${p['sd_usd']:.2f} median=${p['median_usd']:.2f}"]
    if s.get("jarque_bera") is not None:
        lines.append(
            f"  skew={s['skewness']:.3f} excessKurt="
            f"{s['excess_kurtosis']:.3f} JB={s['jarque_bera']:.2f} "
            f"p={s['jb_p_value']:.3g}")
    for label, key in (("gains", "hill_gains"), ("losses", "hill_losses")):
        h = a[key]
        alpha = (f"{h['hill_alpha']:.3f}"
                 if h["hill_alpha"] is not None else "n/a")
        lines.append(f"  Hill {label}: m={h['tail_values']} k={h['k']} "
                     f"alpha={alpha}")
    t = a["beyond_2sigma"]
    if t["share_of_net_beyond"] is not None:
        lines.append(
            f"  beyond +/-2sigma: nAbove={t['n_above']} "
            f"shareAbove={t['share_of_net_above']:.3f} "
            f"nBelow={t['n_below']} "
            f"shareBelow={t['share_of_net_below']:.3f} "
            f"shareBeyond={t['share_of_net_beyond']:.3f}")
    return lines
