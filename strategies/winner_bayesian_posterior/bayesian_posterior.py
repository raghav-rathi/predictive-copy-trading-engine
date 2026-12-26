"""Bayesian posterior for per-trade expectancy (batch 77).

Normal-normal conjugate posterior for the pooled dow+hammer
book's per-trade expectancy mu under a skeptical prior (mean 0,
effective sample size n0 = 50, prior sd = sigma/sqrt(n0), sigma
= in-sample per-trade sd). Reports the posterior after (a)
in-sample trades only and (b) in-sample plus the forward
aggregate (n=16, cum -$1,180.22, same sigma), plus prior
sensitivity n0 in {10, 50, 200} for case (b).
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_bayesian_posterior import risk as R

__all__ = ["analyze", "summary_lines", "posterior", "norm_cdf"]


def norm_cdf(z: float) -> float:
    """Standard normal CDF via erf (no scipy dependency)."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def posterior(sigma: float, data_sum: float, data_n: int,
              n0: float = R.PRIOR_N0,
              prior_mean: float = R.PRIOR_MEAN_USD) -> dict:
    """Normal-normal conjugate posterior for mu.

    Prior: mean `prior_mean`, var sigma^2/n0. Data: `data_n`
    trades summing to `data_sum`, known per-trade sd sigma.
    Posterior mean = (n0*prior_mean + data_sum)/(n0 + data_n),
    posterior sd = sigma/sqrt(n0 + data_n)."""
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    if n0 <= 0:
        raise ValueError("n0 must be positive")
    if data_n < 0:
        raise ValueError("data_n must be non-negative")
    mean = (n0 * prior_mean + data_sum) / (n0 + data_n)
    sd = sigma / math.sqrt(n0 + data_n)
    return {"n0": n0, "prior_mean_usd": prior_mean,
            "prior_sd_usd": sigma / math.sqrt(n0),
            "data_n": int(data_n), "data_sum_usd": float(data_sum),
            "posterior_mean_usd": mean, "posterior_sd_usd": sd,
            "p_mu_positive": norm_cdf(mean / sd)}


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
    pooled = _dist_stats(x)
    sigma = pooled["sd_usd"]
    out = {"trades": n,
           "forward": {"n": R.FORWARD_N,
                       "cum_net_usd": R.FORWARD_CUM_USD,
                       "avg_usd_per_trade":
                           R.FORWARD_CUM_USD / R.FORWARD_N},
           "pooled": pooled,
           "by_underlying": {},
           "sigma_usd": sigma}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _dist_stats(
                g["net_pnl"].to_numpy(float))
    p_after_forward = None
    if sigma > 0:
        in_sample = posterior(sigma, pooled["net_pnl_usd"], n)
        after_forward = posterior(
            sigma, pooled["net_pnl_usd"] + R.FORWARD_CUM_USD,
            n + R.FORWARD_N)
        out["posterior_in_sample_only"] = in_sample
        out["posterior_with_forward"] = after_forward
        out["prior_sensitivity_with_forward"] = {
            str(n0): posterior(
                sigma, pooled["net_pnl_usd"] + R.FORWARD_CUM_USD,
                n + R.FORWARD_N, n0=n0)
            for n0 in R.PRIOR_N0_SENSITIVITY}
        p_after_forward = after_forward["p_mu_positive"]
    passes = bool(n >= R.GATE_MIN_TRADES
                  and p_after_forward is not None
                  and p_after_forward >= R.GATE_MIN_P_POSITIVE)
    out["gate"] = {"p_mu_positive_with_forward": p_after_forward,
                   "gate_min_p_positive": R.GATE_MIN_P_POSITIVE,
                   "prior_n0": R.PRIOR_N0,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif p_after_forward is None:
        out["gate"]["reason"] = "non-positive sigma"
    return out


def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"BAYESIAN_POSTERIOR pooled n={p['trades']} "
             f"net=${p['net_pnl_usd']:.2f} exp=${p['expectancy_usd']:.2f} "
             f"sd=${p['sd_usd']:.2f} median=${p['median_usd']:.2f}"]
    if "posterior_in_sample_only" in a:
        for label, key in (("in-sample only", "posterior_in_sample_only"),
                           ("+forward", "posterior_with_forward")):
            q = a[key]
            lines.append(
                f"  {label} (n0={q['n0']}): post mean="
                f"${q['posterior_mean_usd']:.2f} sd="
                f"${q['posterior_sd_usd']:.2f} "
                f"P(mu>0)={q['p_mu_positive']:.4f}")
        sens = a["prior_sensitivity_with_forward"]
        lines.append("  prior sensitivity (+forward): " + " ".join(
            f"n0={k}: P={sens[k]['p_mu_positive']:.4f} "
            f"mean=${sens[k]['posterior_mean_usd']:.2f}"
            for k in sorted(sens, key=int)))
    return lines
