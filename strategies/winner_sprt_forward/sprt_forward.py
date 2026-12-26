"""SPRT on the forward book vs in-sample expectancy (batch 77).

Forward OOS stands at cum -$1,180.22, n=16. This diagnostic runs
a Sequential Probability Ratio Test of H0: per-trade expectancy
<= 0 against H1: expectancy = in-sample pooled mean mu, using the
normal-approx log-likelihood ratio with in-sample per-trade sd
sigma: LLR = (mu/sigma^2) * (forward_cum - n_forward*mu/2).
Boundaries alpha = beta = 0.05: A = ln(19), B = -ln(19).
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_sprt_forward import risk as R

__all__ = ["analyze", "summary_lines", "log_likelihood_ratio",
           "additional_trades_to_cross_a", "cum_threshold",
           "decision"]


def log_likelihood_ratio(mu: float, sigma: float, n_forward: int,
                         forward_cum: float) -> float:
    """Normal-approx LLR of H1 (mean mu) vs H0 (mean 0), known
    sigma, from the forward aggregate (n_forward, forward_cum)."""
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    if n_forward < 0:
        raise ValueError("n_forward must be non-negative")
    return (mu / sigma ** 2) * (forward_cum - n_forward * mu / 2.0)


def decision(llr: float, boundary_a: float = R.BOUNDARY_A,
             boundary_b: float = R.BOUNDARY_B) -> str:
    """SPRT decision: cross A -> accept H1, cross B -> accept H0."""
    if llr >= boundary_a:
        return "accept_h1"
    if llr <= boundary_b:
        return "accept_h0"
    return "continue"


def additional_trades_to_cross_a(
        mu: float, sigma: float, llr: float,
        boundary_a: float = R.BOUNDARY_A) -> dict:
    """Further trades each earning exactly mu (in-sample
    expectancy) needed for the LLR to reach boundary A. Each such
    trade adds mu^2/(2*sigma^2) to the LLR."""
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    increment = mu ** 2 / (2.0 * sigma ** 2)
    if llr >= boundary_a:
        return {"llr_increment_per_trade_at_mu": increment,
                "additional_trades_exact": 0.0,
                "additional_trades": 0}
    if increment <= 0:
        return {"llr_increment_per_trade_at_mu": increment,
                "additional_trades_exact": None,
                "additional_trades": None}
    exact = (boundary_a - llr) / increment
    return {"llr_increment_per_trade_at_mu": increment,
            "additional_trades_exact": exact,
            "additional_trades": int(math.ceil(exact))}


def cum_threshold(mu: float, sigma: float, horizon: int,
                  boundary: float) -> float | None:
    """Cumulative net at `horizon` trades where LLR = boundary:
    cum = horizon*mu/2 + boundary*sigma^2/mu. For mu > 0, cum at
    or below the B threshold crosses B (decisive against) and cum
    at or above the A threshold crosses A."""
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    if mu == 0:
        return None
    return horizon * mu / 2.0 + boundary * sigma ** 2 / mu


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
    mu, sigma = pooled["expectancy_usd"], pooled["sd_usd"]
    out = {"trades": n,
           "forward": {"n": R.FORWARD_N,
                       "cum_net_usd": R.FORWARD_CUM_USD,
                       "avg_usd_per_trade":
                           R.FORWARD_CUM_USD / R.FORWARD_N},
           "pooled": pooled,
           "by_underlying": {},
           "sprt": {"alpha": R.ALPHA, "beta": R.BETA,
                    "boundary_a": R.BOUNDARY_A,
                    "boundary_b": R.BOUNDARY_B,
                    "mu_usd": mu, "sigma_usd": sigma}}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _dist_stats(
                g["net_pnl"].to_numpy(float))
    llr = None
    if sigma > 0:
        llr = log_likelihood_ratio(mu, sigma, R.FORWARD_N,
                                   R.FORWARD_CUM_USD)
        add = additional_trades_to_cross_a(mu, sigma, llr)
        out["sprt"].update({
            "llr": llr,
            "decision": decision(llr),
            "distance_to_a": R.BOUNDARY_A - llr,
            "distance_to_b": llr - R.BOUNDARY_B,
            **add,
            "additional_trades_cum_at_mu_usd": (
                R.FORWARD_CUM_USD + add["additional_trades"] * mu
                if add["additional_trades"] is not None else None),
            "horizons": {
                str(h): {
                    "cum_crossing_b_usd": cum_threshold(
                        mu, sigma, h, R.BOUNDARY_B),
                    "cum_crossing_a_usd": cum_threshold(
                        mu, sigma, h, R.BOUNDARY_A),
                } for h in R.HORIZONS},
        })
    passes = bool(n >= R.GATE_MIN_TRADES and llr is not None
                  and llr > R.BOUNDARY_B)
    out["gate"] = {"llr": llr, "boundary_b": R.BOUNDARY_B,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif llr is None:
        out["gate"]["reason"] = "non-positive sigma"
    return out


def summary_lines(a: dict) -> list:
    p, s = a["pooled"], a["sprt"]
    lines = [f"SPRT_FORWARD pooled n={p['trades']} "
             f"net=${p['net_pnl_usd']:.2f} exp=${p['expectancy_usd']:.2f} "
             f"sd=${p['sd_usd']:.2f} median=${p['median_usd']:.2f}"]
    if s.get("llr") is not None:
        lines.append(
            f"  forward n={a['forward']['n']} "
            f"cum=${a['forward']['cum_net_usd']:.2f} "
            f"LLR={s['llr']:.4f} A={s['boundary_a']:.4f} "
            f"B={s['boundary_b']:.4f} decision={s['decision']}")
        lines.append(
            f"  additional trades at mu to cross A: "
            f"{s['additional_trades']} "
            f"(exact {s['additional_trades_exact']:.1f}, "
            f"LLR +{s['llr_increment_per_trade_at_mu']:.5f}/trade)")
        for h in sorted(s["horizons"], key=int):
            hz = s["horizons"][h]
            lines.append(
                f"  by n={h}: cum <= ${hz['cum_crossing_b_usd']:.2f} "
                f"crosses B; cum >= ${hz['cum_crossing_a_usd']:.2f} "
                f"crosses A")
    return lines
