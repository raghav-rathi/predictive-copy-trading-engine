"""Information ratio vs BTC buy-and-hold (batch 78).

Daily pooled net PnL (UTC exit date, zero-filled) vs benchmark =
BTC buy-and-hold daily PnL on $10k notional (daily BTC
close-to-close return x $10k, from the local candle cache; first
window day uses last close vs first bar open that day).
Excess = pooled - benchmark. IR = mean(excess)/sd(excess, ddof=1)
* sqrt(365). Also tracking error, correlation, beta.
Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_information_ratio import risk as R

__all__ = ["analyze", "summary_lines", "daily_series",
           "information_ratio"]


def _day_index(ms) -> np.ndarray:
    return (np.asarray(ms, dtype=np.int64) // 86_400_000)


def daily_series(trades: pd.DataFrame, btc: pd.DataFrame,
                 notional: float = R.BENCHMARK_NOTIONAL_USD) -> dict:
    """Aligned daily pooled / benchmark PnL over every UTC day
    spanned by the BTC candles in the window."""
    btc = btc.sort_values("t").reset_index(drop=True)
    days = _day_index(btc["t"].to_numpy())
    first, last = int(days.min()), int(days.max())
    all_days = np.arange(first, last + 1)
    # Last close per day; first bar open of the first day.
    close_by_day = {}
    for d, c in zip(days, btc["c"].to_numpy(float)):
        close_by_day[int(d)] = float(c)
    closes = np.array([close_by_day.get(int(d), np.nan)
                       for d in all_days])
    # Forward-fill any missing day (none expected) for returns.
    for i in range(1, len(closes)):
        if np.isnan(closes[i]):
            closes[i] = closes[i - 1]
    prev = np.empty_like(closes)
    prev[0] = float(btc["o"].iloc[0])
    prev[1:] = closes[:-1]
    bench = (closes / prev - 1.0) * notional
    pooled = np.zeros(len(all_days))
    if len(trades):
        ed = _day_index(trades["exit_t"].to_numpy())
        for d, p in zip(ed, trades["net_pnl"].to_numpy(float)):
            i = int(d) - first
            if 0 <= i < len(pooled):
                pooled[i] += float(p)
    return {"days": all_days, "pooled": pooled, "benchmark": bench,
            "btc_closes": closes}


def information_ratio(excess: np.ndarray) -> float | None:
    excess = np.asarray(excess, dtype=float)
    if len(excess) < 2:
        return None
    sd = float(excess.std(ddof=1))
    if sd <= 0:
        return None
    return float(excess.mean() / sd * math.sqrt(365.0))


def analyze(trades: pd.DataFrame, btc: pd.DataFrame) -> dict:
    n = int(len(trades))
    ds = daily_series(trades, btc)
    pooled, bench = ds["pooled"], ds["benchmark"]
    excess = pooled - bench
    ir = information_ratio(excess)
    te = float(excess.std(ddof=1)) if len(excess) > 1 else 0.0
    corr = beta = None
    if len(pooled) > 1 and pooled.std(ddof=1) > 0 \
            and bench.std(ddof=1) > 0:
        corr = float(np.corrcoef(pooled, bench)[0, 1])
        beta = float(np.cov(pooled, bench, ddof=1)[0, 1]
                     / np.var(bench, ddof=1))
    out = {
        "trades": n, "days": int(len(pooled)),
        "benchmark_notional_usd": R.BENCHMARK_NOTIONAL_USD,
        "pooled_daily": {
            "total_net_usd": float(pooled.sum()),
            "mean_usd": float(pooled.mean()) if len(pooled) else 0.0,
            "sd_usd": float(pooled.std(ddof=1)) if len(pooled) > 1 else 0.0,
            "nonzero_days": int((pooled != 0).sum()),
            "positive_days": int((pooled > 0).sum())},
        "benchmark_daily": {
            "total_pnl_usd": float(bench.sum()),
            "mean_usd": float(bench.mean()) if len(bench) else 0.0,
            "sd_usd": float(bench.std(ddof=1)) if len(bench) > 1 else 0.0,
            "btc_first_close": float(ds["btc_closes"][0]),
            "btc_last_close": float(ds["btc_closes"][-1])},
        "excess_daily": {
            "total_usd": float(excess.sum()),
            "mean_usd": float(excess.mean()) if len(excess) else 0.0,
            "tracking_error_usd": te,
            "tracking_error_annualized_usd": te * math.sqrt(365.0)},
        "information_ratio": ir,
        "correlation_pooled_benchmark": corr,
        "beta_pooled_vs_benchmark": beta,
    }
    passes = bool(n >= R.GATE_MIN_TRADES and ir is not None
                  and ir >= R.GATE_MIN_IR)
    out["gate"] = {"information_ratio": ir,
                   "min_ir": R.GATE_MIN_IR,
                   "min_trades": R.GATE_MIN_TRADES,
                   "passes": passes}
    if n < R.GATE_MIN_TRADES:
        out["gate"]["reason"] = "too few trades"
    elif ir is None:
        out["gate"]["reason"] = "undefined IR (zero tracking error)"
    return out


def summary_lines(a: dict) -> list:
    p, b, e = a["pooled_daily"], a["benchmark_daily"], a["excess_daily"]
    ir = a["information_ratio"]
    return [
        f"INFORMATION_RATIO days={a['days']} trades={a['trades']} "
        f"pooled_net=${p['total_net_usd']:.2f} "
        f"benchmark_net=${b['total_pnl_usd']:.2f} "
        f"excess=${e['total_usd']:.2f}",
        f"  daily mean excess=${e['mean_usd']:.2f} "
        f"tracking_error=${e['tracking_error_usd']:.2f}/day "
        f"(${e['tracking_error_annualized_usd']:.2f} ann.) "
        f"IR={ir if ir is None else round(ir, 4)}",
        f"  corr={a['correlation_pooled_benchmark']} "
        f"beta={a['beta_pooled_vs_benchmark']} "
        f"pooled_sd=${p['sd_usd']:.2f} bench_sd=${b['sd_usd']:.2f} "
        f"nonzero_days={p['nonzero_days']}/{a['days']}",
    ]
