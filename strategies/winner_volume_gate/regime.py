"""Volume regime gate core (batch 64).

Tests whether the registry winners (day_of_week_effect, hammer)
earn their edge in high-volume entries, gating entries to bars
where trailing-24h mean volume exceeds its expanding median.

Regime read on the signal bar (last completed bar before entry
executes at next open): causal, no lookahead. Fewer than 168 bars
of history: entry allowed (median not yet trusted). Equality
vetoes. Contrast batch-62 vol gate (PASS, low-vol) and batch-63
trend gate (FAIL).

Two views, kept distinct (as batches 62-63): diagnostic split of
the ungated trades into allowed/vetoed (partitions the book), and
a gated rerun whose occupancy/sizing re-compound.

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
VOL_WINDOW = 24
MIN_HISTORY = 168

__all__ = ["START_MS", "END_MS", "COINS", "UNDERLYINGS", "SIGNAL_COLS",
           "VOL_WINDOW", "MIN_HISTORY", "trailing_mean_volume",
           "expanding_median_volume", "volume_gate_mask",
           "apply_entry_gate", "entry_regime_labels", "regime_split",
           "evaluate_gate", "trade_metrics", "profit_factor"]


def trailing_mean_volume(volume: pd.Series,
                         window: int = VOL_WINDOW) -> pd.Series:
    """Trailing mean volume; NaN until `window` bars seen."""
    return volume.rolling(window=window, min_periods=window).mean()


def expanding_median_volume(trailing: pd.Series) -> pd.Series:
    """Expanding median of trailing mean volume, causal (bars <= i)."""
    return trailing.expanding(min_periods=1).median()


def volume_gate_mask(df: pd.DataFrame, window: int = VOL_WINDOW,
                     min_history: int = MIN_HISTORY) -> pd.Series:
    """True where entry allowed: high-volume regime or warmup.

    Allowed if bar index < min_history (else-allow rule), else
    trailing-`window` mean volume > its expanding median.
    """
    trailing = trailing_mean_volume(df["v"].astype(float), window)
    median = expanding_median_volume(trailing)
    high = (trailing > median).fillna(False).astype(bool)
    warmup = pd.Series(np.arange(len(df)) < min_history, index=df.index)
    return (high | warmup).astype(bool)


def entry_regime_labels(trades: pd.DataFrame, bar_times,
                        keep_mask) -> pd.Series:
    """'allowed'/'vetoed'/'unknown' per closed trade.

    Signal bar = entry index - 1, matching the gate.
    """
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
