"""Bootstrap ruin probability of the pooled winner book (batch 77).

At the fixed trade size as backtested (~$10k notional/trade, no
resizing), iid-bootstrap 20,000 paths of 500 trades from the
pooled dow+hammer per-trade net PnL distribution and ask how
often cumulative PnL ever falls to -$B for bankrolls
$2,000/$5,000/$10,000, plus the median maximum drawdown along
paths and P(cumulative PnL > 0 at the horizon).

Honest caveat: iid resampling destroys the autocorrelation and
loss clustering found in earlier batches (batch 71 lag-1 +0.381;
batch 74 losses cluster), so ruin here is UNDERSTATED.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_ruin_probability import risk as R

__all__ = ["analyze", "summary_lines", "bootstrap_ruin",
           "path_max_drawdowns"]


def path_max_drawdowns(cum_path: np.ndarray) -> np.ndarray:
    """Peak-to-trough drawdown (positive USD) of each cumulative
    PnL path, with the 0 start included in the running peak."""
    cum_path = np.asarray(cum_path, dtype=float)
    if cum_path.ndim != 2 or not cum_path.size:
        return np.array([])
    with_start = np.hstack([np.zeros((cum_path.shape[0], 1)), cum_path])
    peak = np.maximum.accumulate(with_start, axis=1)
    return (peak - with_start).max(axis=1)


def bootstrap_ruin(x: np.ndarray,
                   bankrolls=R.BANKROLLS_USD,
                   horizon: int = R.HORIZON_TRADES,
                   n_paths: int = R.N_PATHS,
                   seed: int = R.BOOTSTRAP_SEED) -> dict:
    """Seeded iid bootstrap of cumulative PnL paths.

    Ruin for bankroll B = cumulative PnL <= -B at any point in
    the first `horizon` trades. Fixed trade size throughout."""
    x = np.asarray(x, dtype=float)
    if not len(x) or horizon < 1 or n_paths < 1:
        return {"paths": 0, "horizon_trades": int(horizon),
                "bankrolls": {}}
    rng = np.random.default_rng(seed)
    draws = rng.choice(x, size=(n_paths, horizon), replace=True)
    cum_path = np.cumsum(draws, axis=1)
    path_min = cum_path.min(axis=1)
    final = cum_path[:, -1]
    max_dd = path_max_drawdowns(cum_path)
    out = {"paths": int(n_paths), "seed": int(seed),
           "horizon_trades": int(horizon),
           "p_cum_positive_at_horizon": float((final > 0).mean()),
           "median_final_cum_usd": float(np.median(final)),
           "q05_final_cum_usd": float(np.quantile(final, 0.05)),
           "q95_final_cum_usd": float(np.quantile(final, 0.95)),
           "median_max_drawdown_usd": float(np.median(max_dd)),
           "q75_max_drawdown_usd": float(np.quantile(max_dd, 0.75)),
           "q95_max_drawdown_usd": float(np.quantile(max_dd, 0.95)),
           "bankrolls": {}}
    for b in bankrolls:
        out["bankrolls"][str(int(b))] = {
            "bankroll_usd": float(b),
            "ruin_probability": float((path_min <= -float(b)).mean()),
        }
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
    boot = bootstrap_ruin(x)
    out = {"trades": n,
           "pooled": _dist_stats(x),
           "by_underlying": {},
           "bootstrap": boot}
    if n and "underlying" in trades.columns:
        for slug, g in trades.groupby("underlying", sort=True):
            out["by_underlying"][str(slug)] = _dist_stats(
                g["net_pnl"].to_numpy(float))
    ruin_gate = boot.get("bankrolls", {}).get(
        str(int(R.GATE_BANKROLL_USD)), {}).get("ruin_probability")
    passes = bool(n >= R.GATE_MIN_TRADES and ruin_gate is not None
                  and ruin_gate < R.GATE_MAX_RUIN_PROB)
    out["gate"] = {"ruin_probability_gate_bankroll": ruin_gate,
                   "gate_bankroll_usd": R.GATE_BANKROLL_USD,
                   "gate_max_ruin_probability": R.GATE_MAX_RUIN_PROB,
                   "horizon_trades": R.HORIZON_TRADES,
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"RUIN pooled n={p['trades']} "
             f"net=${p['net_pnl_usd']:.2f} exp=${p['expectancy_usd']:.2f} "
             f"sd=${p['sd_usd']:.2f} median=${p['median_usd']:.2f}"]
    b = a["bootstrap"]
    if b.get("paths"):
        for key in sorted(b["bankrolls"], key=int):
            bk = b["bankrolls"][key]
            lines.append(
                f"  bankroll=${bk['bankroll_usd']:,.0f}: "
                f"P(ruin in {b['horizon_trades']} trades)="
                f"{bk['ruin_probability']:.4f}")
        lines.append(
            f"  median maxDD=${b['median_max_drawdown_usd']:.2f} "
            f"q95 maxDD=${b['q95_max_drawdown_usd']:.2f} "
            f"P(cum>0 at horizon)={b['p_cum_positive_at_horizon']:.3f} "
            f"median final=${b['median_final_cum_usd']:.2f}")
    return lines
