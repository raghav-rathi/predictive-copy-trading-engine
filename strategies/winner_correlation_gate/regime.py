"""Correlation regime gate core (batch 64).

Tests whether the registry winners (day_of_week_effect, hammer)
earn their edge in a diversified regime: mean pairwise rolling
168h correlation of BTC/ETH/HYPE 1h log returns below its
expanding median. One global mask by timestamp for all coins.

Timing: rho is shifted 1 bar, so the mask on signal bar t uses
the rolling window ending at t-1 — causal with a bar to spare.
Warmup (rho or its expanding median, min_periods=168, undefined)
vetoes: stand aside, as batches 62-63.

Two views, kept distinct: diagnostic split of the ungated trades
into allowed/vetoed (partitions the book), and a gated rerun
whose occupancy/sizing re-compound.

Gate (pre-registered in CALIBRATION.md): PASS only if gated
expectancy > ungated AND >=50% of ungated net retained.
Paper only.
"""

import numpy as np
import pandas as pd

from strategies.volatility_regime_gate.regime import (  # reuse, don't copy
    apply_entry_gate, profit_factor, trade_metrics)

START_MS = 1773525600000
END_MS = 1797170400000  # exclusive; 2026-12-13 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")
CORR_WINDOW = 168
MEDIAN_MIN_PERIODS = 168
PAIRS = (("BTC", "ETH"), ("BTC", "HYPE"), ("ETH", "HYPE"))

__all__ = ["START_MS", "END_MS", "COINS", "UNDERLYINGS", "SIGNAL_COLS",
           "CORR_WINDOW", "MEDIAN_MIN_PERIODS", "PAIRS", "log_returns",
           "mean_pairwise_rho", "correlation_gate", "mask_for_times",
           "apply_entry_gate", "entry_regime_labels", "regime_split",
           "evaluate_gate", "trade_metrics", "profit_factor",
           "rho_distribution"]


def log_returns(frames: dict) -> pd.DataFrame:
    """1h log returns per coin, aligned (inner join) by timestamp t.

    frames: {coin: df with t, c}. Returns DataFrame indexed by t
    with one column per coin; rows with any NaN dropped.
    """
    cols = {}
    for coin, df in frames.items():
        s = pd.Series(df["c"].astype(float).to_numpy(),
                      index=df["t"].astype("int64").to_numpy())
        s = s[~s.index.duplicated(keep="first")].sort_index()
        cols[coin] = np.log(s / s.shift(1))
    return pd.DataFrame(cols).dropna()


def mean_pairwise_rho(returns: pd.DataFrame,
                      window: int = CORR_WINDOW) -> pd.Series:
    """Mean of the 3 pairwise rolling correlations; NaN in warmup."""
    pair_rhos = [returns[a].rolling(window=window, min_periods=window)
                 .corr(returns[b]) for a, b in PAIRS]
    return pd.concat(pair_rhos, axis=1).mean(axis=1)


def correlation_gate(frames: dict, window: int = CORR_WINDOW,
                     median_min_periods: int = MEDIAN_MIN_PERIODS):
    """(shifted_rho, expanding_median, keep_mask) indexed by t.

    keep = shifted rho < expanding median of shifted rho;
    undefined (warmup) is False. Equality vetoes.
    """
    rho = mean_pairwise_rho(log_returns(frames), window).shift(1)
    median = rho.expanding(min_periods=median_min_periods).median()
    keep = (rho < median).fillna(False).astype(bool)
    return rho, median, keep


def mask_for_times(keep: pd.Series, bar_times) -> np.ndarray:
    """Global keep mask mapped onto one coin's bar timestamps.

    Timestamps absent from the correlation index veto (False).
    """
    return keep.reindex([int(t) for t in bar_times]).fillna(False) \
        .to_numpy(bool)


def rho_distribution(rho: pd.Series) -> dict:
    """Distribution summary of (shifted) mean pairwise rho."""
    x = rho.dropna().to_numpy(float)
    if len(x) == 0:
        return {"n": 0}
    qs = np.quantile(x, [0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0])
    return {
        "n": int(len(x)), "mean": float(x.mean()), "std": float(x.std()),
        "min": float(qs[0]), "p10": float(qs[1]), "p25": float(qs[2]),
        "median": float(qs[3]), "p75": float(qs[4]), "p90": float(qs[5]),
        "max": float(qs[6]),
        "frac_below_0": float((x < 0).mean()),
        "frac_above_0p5": float((x > 0.5).mean()),
    }


def entry_regime_labels(trades: pd.DataFrame, bar_times,
                        keep_mask) -> pd.Series:
    """'allowed'/'vetoed'/'unknown' per closed trade (signal bar)."""
    index_of = {int(t): i for i, t in enumerate(bar_times)}
    keep = np.asarray(keep_mask, bool)
    labels = []
    for t in trades["entry_t"]:
        i = index_of.get(int(t))
        if i is None or i == 0:
            labels.append("unknown")
        else:
            labels.append("allowed" if keep[i - 1] else "vetoed")
    return pd.Series(labels, index=trades.index)


def regime_split(trades: pd.DataFrame) -> dict:
    """Diagnostic allowed/vetoed split; buckets partition input."""
    out = {}
    for label in ("allowed", "vetoed", "unknown"):
        sub = trades[trades["regime"] == label]
        if label == "unknown" and len(sub) == 0:
            continue
        out[label] = trade_metrics(sub)
    return out


def evaluate_gate(gated: dict, ungated: dict) -> dict:
    """Pre-registered gate: both conditions required.

    Trade retention reported, not a condition. Non-positive
    ungated net fails closed.
    """
    cond_exp = bool(gated["expectancy_usd"] > ungated["expectancy_usd"])
    net_ret = (gated["net_pnl_usd"] / ungated["net_pnl_usd"]
               if ungated["net_pnl_usd"] > 0 else 0.0)
    trade_ret = (gated["trades"] / ungated["trades"]
                 if ungated["trades"] > 0 else 0.0)
    cond_net = bool(net_ret >= 0.50)
    return {
        "gated_expectancy_gt_ungated": cond_exp,
        "net_retention": float(net_ret),
        "net_retention_ge_50pct": cond_net,
        "trade_retention": float(trade_ret),
        "passes": bool(cond_exp and cond_net),
    }
