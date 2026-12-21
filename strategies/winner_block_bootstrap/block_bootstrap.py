"""Moving-block bootstrap CI for pooled winner expectancy (batch 72).

Batch 71: per-trade net PnL is serially correlated (lag1 +0.381
pooled), so an iid bootstrap CI for mean per-trade net PnL is
too narrow. Here: moving-block bootstrap (non-circular) at
block lengths 5/10/20 vs the L=1 iid baseline, 4000 resamples,
fixed seed, percentile 95% CI — pooled and per underlying.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_block_bootstrap import risk as R

__all__ = ["analyze", "summary_lines", "block_bootstrap_means",
           "bootstrap_stats"]


def block_bootstrap_means(x: np.ndarray, block_length: int,
                          n_resamples: int, seed: int) -> np.ndarray:
    """Resample means under the moving-block bootstrap.

    Blocks of length L start uniformly in 0..n-L (non-circular);
    ceil(n/L) blocks are concatenated and truncated to n.
    L=1 reduces to the ordinary iid bootstrap. L is capped at n.
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n == 0 or n_resamples <= 0:
        return np.array([])
    L = max(1, min(int(block_length), n))
    rng = np.random.default_rng(seed)
    k = math.ceil(n / L)
    starts = rng.integers(0, n - L + 1, size=(n_resamples, k))
    idx = (starts[:, :, None] + np.arange(L)[None, None, :])
    idx = idx.reshape(n_resamples, k * L)[:, :n]
    return x[idx].mean(axis=1)


def bootstrap_stats(x: np.ndarray, seed: int) -> dict:
    """Percentile CIs at every configured block length for mean(x)."""
    x = np.asarray(x, dtype=float)
    n = int(len(x))
    out = {"n": n, "mean_usd": float(x.mean()) if n else 0.0,
           "std_usd": float(x.std(ddof=1)) if n > 1 else 0.0,
           "blocks": {}}
    iid_width = None
    for L in R.BLOCK_LENGTHS:
        means = block_bootstrap_means(x, L, R.N_RESAMPLES, seed)
        if len(means):
            lo, hi = np.percentile(means, [2.5, 97.5])
            block = {"block_length": int(L),
                     "ci95_lo_usd": float(lo), "ci95_hi_usd": float(hi),
                     "ci95_width_usd": float(hi - lo),
                     "bootstrap_se_usd": float(means.std(ddof=1)),
                     "frac_means_le_zero": float((means <= 0).mean())}
        else:
            block = {"block_length": int(L), "ci95_lo_usd": 0.0,
                     "ci95_hi_usd": 0.0, "ci95_width_usd": 0.0,
                     "bootstrap_se_usd": 0.0, "frac_means_le_zero": 1.0}
        if L == 1:
            iid_width = block["ci95_width_usd"]
        block["width_ratio_vs_iid"] = (
            float(block["ci95_width_usd"] / iid_width)
            if iid_width else 0.0)
        out["blocks"][str(L)] = block
    return out


def _sorted(trades: pd.DataFrame) -> pd.DataFrame:
    if not len(trades):
        return trades
    cols = [c for c in ("exit_t", "entry_t", "underlying", "coin")
            if c in trades.columns]
    return trades.sort_values(cols).reset_index(drop=True) if cols else trades


def analyze(trades: pd.DataFrame) -> dict:
    t = _sorted(trades)
    x = t["net_pnl"].to_numpy(float) if len(t) else np.array([])
    pooled = bootstrap_stats(x, R.SEED)
    pooled["trades"] = pooled.pop("n")
    out = {"trades": int(len(t)),
           "total_net_pnl_usd": float(x.sum()) if len(x) else 0.0,
           "n_resamples": R.N_RESAMPLES, "seed": R.SEED,
           "pooled": pooled, "by_underlying": {}}
    if len(t) and "underlying" in t.columns:
        # Deterministic per-underlying seeds: 73, 74, ... sorted slug.
        for i, (slug, g) in enumerate(t.groupby("underlying", sort=True)):
            s = bootstrap_stats(g["net_pnl"].to_numpy(float), R.SEED + 1 + i)
            s["trades"] = s.pop("n")
            out["by_underlying"][str(slug)] = s
    gate_block = pooled["blocks"][str(R.GATE_BLOCK_LENGTH)]
    passes = bool(len(t) >= R.GATE_MIN_TRADES
                  and gate_block["ci95_lo_usd"] > 0.0)
    out["gate"] = {"gate_block_length": R.GATE_BLOCK_LENGTH,
                   "pooled_ci95_lo_usd": gate_block["ci95_lo_usd"],
                   "pooled_ci95_hi_usd": gate_block["ci95_hi_usd"],
                   "pooled_iid_ci95_lo_usd":
                       pooled["blocks"]["1"]["ci95_lo_usd"],
                   "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if len(t) < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(name, s):
        parts = []
        for L in R.BLOCK_LENGTHS:
            b = s["blocks"][str(L)]
            parts.append(f"L{L}=[{b['ci95_lo_usd']:+.2f},"
                         f"{b['ci95_hi_usd']:+.2f}]"
                         f"(w={b['ci95_width_usd']:.2f},"
                         f"x{b['width_ratio_vs_iid']:.2f})")
        return (f"BLOCKBOOT {name} n={s['trades']} "
                f"mean=${s['mean_usd']:.2f} " + " ".join(parts))
    lines = [fmt("pooled", a["pooled"])]
    for slug, s in sorted(a["by_underlying"].items()):
        lines.append(fmt(slug, s))
    return lines
