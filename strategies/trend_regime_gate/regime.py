"""Trend regime gate core (batch 63).

Tests whether the registry winners (day_of_week_effect, hammer)
earn their edge trend-aligned or anti-aligned, gating entries to
longs-only-above / shorts-only-below the 1h EMA(200).

Regime read on the signal bar (last completed bar before entry
executes at next open): causal, no lookahead. Warmup bars (EMA
undefined, first 199) and exact-equality bars align with neither
side; the gated book stands aside there.

Two views, kept distinct (as batch 62): diagnostic split of the
ungated trades into aligned/anti-aligned (partitions the book),
and a gated rerun whose occupancy/sizing re-compound.

Gate (pre-registered in CALIBRATION.md): PASS only if gated
expectancy > ungated AND >=50% net retained with >=40% trades.
Paper only.
"""

import numpy as np
import pandas as pd

from strategies.volatility_regime_gate.regime import (  # reuse, don't copy
    evaluate_gate, profit_factor, trade_metrics)

START_MS = 1773525600000
END_MS = 1797084000000  # exclusive
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")
EMA_SPAN = 200

__all__ = ["START_MS", "END_MS", "COINS", "UNDERLYINGS", "SIGNAL_COLS",
           "EMA_SPAN", "ema", "trend_masks", "apply_trend_gate",
           "entry_alignment_labels", "alignment_split",
           "evaluate_gate", "trade_metrics", "profit_factor"]


def ema(close: pd.Series, span: int = EMA_SPAN) -> pd.Series:
    """Causal EMA; NaN until `span` bars seen (min_periods=span)."""
    return close.ewm(span=span, adjust=False, min_periods=span).mean()


def trend_masks(df: pd.DataFrame, span: int = EMA_SPAN):
    """(above, below) bool Series: close vs EMA on each bar.

    Warmup/equality bars are False in both.
    """
    e = ema(df["c"], span)
    above = (df["c"] > e).fillna(False).astype(bool)
    below = (df["c"] < e).fillna(False).astype(bool)
    return above, below


def apply_trend_gate(df: pd.DataFrame, above, below,
                     aligned: bool = True) -> pd.DataFrame:
    """Mask entries to trend-aligned (or anti-aligned if not).

    Aligned: long_entry &= above, short_entry &= below.
    Exits untouched; original frame not modified.
    """
    out = df.copy()
    a = np.asarray(above, dtype=bool)
    b = np.asarray(below, dtype=bool)
    if len(a) != len(out) or len(b) != len(out):
        raise ValueError(f"mask len {len(a)}/{len(b)} != frame {len(out)}")
    long_keep, short_keep = (a, b) if aligned else (b, a)
    out["long_entry"] = out["long_entry"].fillna(False).to_numpy(bool) & long_keep
    out["short_entry"] = out["short_entry"].fillna(False).to_numpy(bool) & short_keep
    return out


def entry_alignment_labels(trades: pd.DataFrame, bar_times,
                           above, below) -> pd.Series:
    """'aligned'/'anti'/'unknown' per closed trade.

    Signal bar = entry index - 1. Long above EMA or short below =
    aligned; long below or short above = anti; warmup/equality/
    unmatched = unknown.
    """
    index_of = {int(t): i for i, t in enumerate(bar_times)}
    a, b = np.asarray(above, bool), np.asarray(below, bool)
    labels = []
    for t, side in zip(trades["entry_t"], trades["side"]):
        i = index_of.get(int(t))
        if i is None or i == 0 or not (a[i - 1] or b[i - 1]):
            labels.append("unknown")
        elif (side == "long") == bool(a[i - 1]):
            labels.append("aligned")
        else:
            labels.append("anti")
    return pd.Series(labels, index=trades.index)


def alignment_split(trades: pd.DataFrame) -> dict:
    """Diagnostic aligned/anti split; buckets partition the input."""
    out = {}
    for label in ("aligned", "anti", "unknown"):
        sub = trades[trades["regime"] == label]
        if label == "unknown" and len(sub) == 0:
            continue
        out[label] = trade_metrics(sub)
    return out
