"""Excursion anatomy (MFE/MAE) of the pooled dow+hammer trades (batch 64).

Question: do the registry winners' exits capture a real share of
the favourable excursion their trades actually offered, and how
deep do winning trades go underwater first? A book can be
net-positive while systematically giving back most of its MFE
(exits too slow) or while winners routinely survive -150bp MAE
(sizing/stop fragility the net number hides).

Method: rerun the pooled book exactly as winner_coin_split does
(same signal frames, cascade_filter_v2 risk configs, maker-haircut
9bp RT primary, taker 11bp sensitivity), collect every closed
trade, then for each trade walk the 1h bars from entry bar to exit
bar inclusive and measure, signed from the trade's perspective:

  * MFE (maximum favourable excursion), bp and $: best price the
    trade ever saw (bar high for longs, bar low for shorts)
    relative to entry. >= 0 by construction (clipped).
  * MAE (maximum adverse excursion), bp and $: worst price seen
    (bar low for longs, bar high for shorts) relative to entry.
    <= 0 by construction (clipped).
  * capture ratio = realised gross PnL / MFE $ (undefined when
    MFE $ == 0; those trades are excluded from capture stats and
    counted separately). Gross, not net: fees are a cost-model
    overlay, capture is about exit timing.
  * give-back = MFE $ - realised gross $ (and the bp analogue).
  * ever +50bp / ever -50bp flags from MFE/MAE bp.
  * winners vs losers split by net PnL > 0 under the cost model.

Caveat: 1h-bar MFE/MAE is a lower bound on intrabar excursion —
the true tick path inside each hour (and the ordering of high vs
low within a bar) is unobserved, entry/exit bars are partial, and
whether MFE was reachable before MAE forced a stop cannot be
read off bar extremes alone. Treat excursions as floors, not
exact path measurements.

This is a diagnostic of one trade set. The counted print is the
winner book once; nothing here is a new book and no subset may be
added to another. Never double-count.

Gate (pre-registered in CALIBRATION.md, haircut model): PASS only
if median capture ratio >= 0.35 AND median winner MAE > -60bp.
Reported honestly either way; taker is sensitivity only.

Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["compute_excursions", "summarize", "summarize_group",
           "evaluate_gate"]

_TRADE_COLS = ("underlying", "coin", "side", "entry_t", "exit_t",
               "entry_px", "qty", "gross_pnl", "net_pnl", "fees_usd")


def _excursion_row(trade, bars: pd.DataFrame) -> dict:
    """MFE/MAE for one trade over bars entry_t..exit_t inclusive."""
    t = bars["t"].to_numpy()
    lo = int(np.searchsorted(t, int(trade["entry_t"]), side="left"))
    hi = int(np.searchsorted(t, int(trade["exit_t"]), side="right"))
    seg = bars.iloc[lo:hi]
    if len(seg) == 0:
        raise ValueError(
            f"no bars for trade entry_t={trade['entry_t']} "
            f"exit_t={trade['exit_t']} coin={trade['coin']}")
    entry = float(trade["entry_px"])
    qty = float(trade["qty"])
    notional = entry * qty
    max_h = float(seg["h"].max())
    min_l = float(seg["l"].min())
    if trade["side"] == "long":
        mfe_bp = (max_h / entry - 1.0) * 1e4
        mae_bp = (min_l / entry - 1.0) * 1e4
    elif trade["side"] == "short":
        mfe_bp = (1.0 - min_l / entry) * 1e4
        mae_bp = (1.0 - max_h / entry) * 1e4
    else:
        raise ValueError(f"unknown side {trade['side']!r}")
    mfe_bp = max(mfe_bp, 0.0)
    mae_bp = min(mae_bp, 0.0)
    mfe_usd = mfe_bp / 1e4 * notional
    mae_usd = mae_bp / 1e4 * notional
    gross = float(trade["gross_pnl"])
    gross_bp = gross / notional * 1e4 if notional else 0.0
    return {
        "underlying": trade["underlying"], "coin": trade["coin"],
        "side": trade["side"], "entry_t": int(trade["entry_t"]),
        "exit_t": int(trade["exit_t"]), "bars_walked": int(len(seg)),
        "net_pnl": float(trade["net_pnl"]), "gross_pnl": gross,
        "fees_usd": float(trade["fees_usd"]),
        "gross_bp": gross_bp,
        "mfe_bp": mfe_bp, "mae_bp": mae_bp,
        "mfe_usd": mfe_usd, "mae_usd": mae_usd,
        "capture_ratio": (gross / mfe_usd) if mfe_usd > 0 else np.nan,
        "giveback_usd": mfe_usd - gross,
        "giveback_bp": mfe_bp - gross_bp,
        "ever_plus_50bp": bool(mfe_bp >= 50.0),
        "ever_minus_50bp": bool(mae_bp <= -50.0),
        "is_winner": bool(float(trade["net_pnl"]) > 0),
    }


def compute_excursions(trades: pd.DataFrame,
                       bars_by_coin: dict) -> pd.DataFrame:
    """One excursion row per closed trade. Empty-safe."""
    for col in _TRADE_COLS:
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")
    rows = [_excursion_row(tr, bars_by_coin[tr["coin"]])
            for _, tr in trades.iterrows()]
    return pd.DataFrame(rows)


def _stats(x: pd.Series) -> dict:
    x = x.dropna().to_numpy(dtype=float)
    if len(x) == 0:
        return {"n": 0, "median": None, "mean": None,
                "p25": None, "p75": None}
    return {"n": int(len(x)), "median": float(np.median(x)),
            "mean": float(x.mean()),
            "p25": float(np.percentile(x, 25)),
            "p75": float(np.percentile(x, 75))}


def summarize_group(exc: pd.DataFrame) -> dict:
    """Excursion summary for one (sub)set of trades. Empty-safe."""
    n = len(exc)
    if n == 0:
        return {"trades": 0, "net_pnl_usd": 0.0, "gross_pnl_usd": 0.0,
                "total_fees_usd": 0.0, "win_rate": 0.0,
                "mfe_bp": _stats(pd.Series(dtype=float)),
                "mae_bp": _stats(pd.Series(dtype=float)),
                "capture_ratio": _stats(pd.Series(dtype=float)),
                "capture_excluded_mfe_zero": 0,
                "giveback_usd": _stats(pd.Series(dtype=float)),
                "giveback_bp": _stats(pd.Series(dtype=float)),
                "pct_ever_plus_50bp": 0.0, "pct_ever_minus_50bp": 0.0,
                "median_bars_walked": None}
    return {
        "trades": int(n),
        "net_pnl_usd": float(exc["net_pnl"].sum()),
        "gross_pnl_usd": float(exc["gross_pnl"].sum()),
        "total_fees_usd": float(exc["fees_usd"].sum()),
        "win_rate": float(exc["is_winner"].mean()),
        "mfe_bp": _stats(exc["mfe_bp"]),
        "mae_bp": _stats(exc["mae_bp"]),
        "mfe_usd": _stats(exc["mfe_usd"]),
        "mae_usd": _stats(exc["mae_usd"]),
        "capture_ratio": _stats(exc["capture_ratio"]),
        "capture_excluded_mfe_zero": int(exc["capture_ratio"].isna().sum()),
        "giveback_usd": _stats(exc["giveback_usd"]),
        "giveback_bp": _stats(exc["giveback_bp"]),
        "pct_ever_plus_50bp": float(exc["ever_plus_50bp"].mean()),
        "pct_ever_minus_50bp": float(exc["ever_minus_50bp"].mean()),
        "median_bars_walked": float(exc["bars_walked"].median()),
    }


def summarize(exc: pd.DataFrame, slugs, coins) -> dict:
    """Overall / winners / losers / per-slug / per-coin summaries."""
    return {
        "overall": summarize_group(exc),
        "winners": summarize_group(exc[exc["is_winner"]]) if len(exc)
                   else summarize_group(exc),
        "losers": summarize_group(exc[~exc["is_winner"]]) if len(exc)
                  else summarize_group(exc),
        "by_slug": {s: summarize_group(exc[exc["underlying"] == s])
                    for s in slugs},
        "by_coin": {c: summarize_group(exc[exc["coin"] == c])
                    for c in coins},
    }


def evaluate_gate(summary: dict,
                  min_median_capture: float = 0.35,
                  min_median_winner_mae_bp: float = -60.0) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    PASS only if median capture ratio (all trades with MFE > 0)
    >= 0.35 AND median winner MAE > -60bp. Fails closed when either
    statistic is undefined (no trades / no winners).
    """
    cap = summary["overall"]["capture_ratio"]["median"]
    wmae = summary["winners"]["mae_bp"]["median"]
    cond_cap = bool(cap is not None and cap >= min_median_capture)
    cond_mae = bool(wmae is not None and wmae > min_median_winner_mae_bp)
    return {
        "median_capture_ratio": cap,
        "min_median_capture_ratio": min_median_capture,
        "capture_condition": cond_cap,
        "median_winner_mae_bp": wmae,
        "min_median_winner_mae_bp": min_median_winner_mae_bp,
        "winner_mae_condition": cond_mae,
        "passes": bool(cond_cap and cond_mae),
    }
