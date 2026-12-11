"""Volatility regime gate core (batch 62).

Tests whether the registry winners (day_of_week_effect, hammer)
earn their edge in low- or high-volatility entries, and whether
gating entries to the low-vol regime improves the book.

Regime definition (no lookahead): ATR%(14) = Wilder ATR(14)/close
* 100 on each bar, classified against the EXPANDING median of that
coin's ATR% up to and including that bar. Low = ATR% <= expanding
median, high = ATR% > expanding median. The classification used
for an entry is the one on the signal bar — the last completed bar
before the entry executes at the next bar's open — so the gate
only ever uses information available at the entry decision. (The
entry bar's own close is NOT used; that would be lookahead.)

Two views, kept distinct:
- Diagnostic split: the ungated book's closed trades bucketed by
  entry regime (expectancy/PF/net per bucket). A re-slice of the
  same trades — buckets partition the book, never double-counted
  as extra books.
- Gated book: a real backtest rerun with entry signals masked out
  on high-vol signal bars (exits untouched). Occupancy and sizing
  re-compound, so gated trades are not simply the low-vol subset
  of ungated trades; both views are reported and labelled.

Gate (pre-registered in CALIBRATION.md): PASS only if the gated
(low-vol-only) book's expectancy > ungated expectancy AND it
retains >= 50% of ungated net with >= 40% of ungated trades.
If high-vol entries are actually the better bucket, that is
reported two-sided and honestly — the gate still fails.

Paper only.
"""

import numpy as np
import pandas as pd

from strategies.base import atr

START_MS = 1773525600000
END_MS = 1796997600000  # exclusive; last bar 2026-12-11 13:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")
ENTRY_COLS = ("long_entry", "short_entry")
ATR_WINDOW = 14

__all__ = ["START_MS", "END_MS", "COINS", "UNDERLYINGS", "SIGNAL_COLS",
           "ENTRY_COLS", "ATR_WINDOW", "atr_pct", "expanding_median",
           "low_vol_mask", "apply_entry_gate", "entry_regime_labels",
           "regime_split", "evaluate_gate", "trade_metrics",
           "profit_factor"]


def profit_factor(pnls) -> float:
    x = np.asarray(pnls, dtype=float)
    gross_win = float(x[x > 0].sum())
    gross_loss = float(-x[x <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def trade_metrics(trades: pd.DataFrame) -> dict:
    """Trade-level metrics for a (sub)set of closed trades.

    No Sharpe/maxDD: a diagnostic slice has no equity curve of its
    own. Those are reported only for the real gated/ungated books.
    """
    n = len(trades)
    if n == 0:
        return {"trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "expectancy_usd": 0.0, "profit_factor": 0.0}
    net = trades["net_pnl"].to_numpy(float)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "expectancy_usd": float(net.mean()),
        "profit_factor": profit_factor(net),
    }


def atr_pct(df: pd.DataFrame, window: int = ATR_WINDOW) -> pd.Series:
    """ATR(window) as % of close, per bar. NaN during warmup."""
    return atr(df["h"], df["l"], df["c"], window) / df["c"] * 100.0


def expanding_median(series: pd.Series,
                     min_periods: int = ATR_WINDOW) -> pd.Series:
    """Median of all values up to and including each bar.

    Expanding, never full-sample: bar i's threshold uses bars
    <= i only, so classification is causal.
    """
    return series.expanding(min_periods=min_periods).median()


def low_vol_mask(df: pd.DataFrame, window: int = ATR_WINDOW) -> pd.Series:
    """True where ATR% <= its expanding median (low-vol regime).

    Warmup bars (ATR% or median undefined) are False: unclassified
    is not low-vol, so the gated book stands aside there. Both
    underlyings' warmups (30/60 bars) exceed the 14-bar ATR warmup,
    so this binds on at most the first few signal bars.
    """
    pct = atr_pct(df, window)
    med = expanding_median(pct, min_periods=window)
    return (pct <= med).fillna(False).astype(bool)


def apply_entry_gate(df: pd.DataFrame, keep_mask) -> pd.DataFrame:
    """Mask entry signals to bars where keep_mask is True.

    Exits are untouched: the gate decides whether to open, never
    whether to close. Original frame is not modified.
    """
    out = df.copy()
    keep = np.asarray(keep_mask, dtype=bool)
    if len(keep) != len(out):
        raise ValueError(f"mask len {len(keep)} != frame len {len(out)}")
    for col in ENTRY_COLS:
        out[col] = out[col].fillna(False).to_numpy(bool) & keep
    return out


def entry_regime_labels(trades: pd.DataFrame, bar_times,
                        low_mask) -> pd.Series:
    """'low'/'high' label per closed trade, by entry regime.

    entry_t is the execution bar's open; the regime is read from
    the preceding signal bar (entry index - 1), matching the gate.
    Trades whose entry bar is not in bar_times, or is the first
    bar, are labelled 'unknown'.
    """
    index_of = {int(t): i for i, t in enumerate(bar_times)}
    low = np.asarray(low_mask, dtype=bool)
    labels = []
    for t in trades["entry_t"]:
        i = index_of.get(int(t))
        if i is None or i == 0:
            labels.append("unknown")
        else:
            labels.append("low" if low[i - 1] else "high")
    return pd.Series(labels, index=trades.index)


def regime_split(trades: pd.DataFrame) -> dict:
    """Diagnostic low/high split of a trade set with a 'regime' col.

    Buckets partition the input trades (plus 'unknown' if any);
    their nets sum to the book net. Diagnostic only.
    """
    out = {}
    for label in ("low", "high", "unknown"):
        sub = trades[trades["regime"] == label]
        if label == "unknown" and len(sub) == 0:
            continue
        out[label] = trade_metrics(sub)
    return out


def evaluate_gate(gated: dict, ungated: dict) -> dict:
    """Pre-registered gate (CALIBRATION.md): all three required.

    gated/ungated are combined-book metric dicts with trades,
    net_pnl_usd, expectancy_usd. Retention ratios are against the
    ungated book; if ungated net/trades are non-positive the
    retention conditions fail closed.
    """
    cond_exp = bool(gated["expectancy_usd"] > ungated["expectancy_usd"])
    net_ret = (gated["net_pnl_usd"] / ungated["net_pnl_usd"]
               if ungated["net_pnl_usd"] > 0 else 0.0)
    trade_ret = (gated["trades"] / ungated["trades"]
                 if ungated["trades"] > 0 else 0.0)
    cond_net = bool(net_ret >= 0.50)
    cond_trades = bool(trade_ret >= 0.40)
    return {
        "gated_expectancy_gt_ungated": cond_exp,
        "net_retention": float(net_ret),
        "net_retention_ge_50pct": cond_net,
        "trade_retention": float(trade_ret),
        "trade_retention_ge_40pct": cond_trades,
        "passes": bool(cond_exp and cond_net and cond_trades),
    }
