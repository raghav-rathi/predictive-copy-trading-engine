"""BTC trend-regime split of the pooled dow+hammer book (batch 80).

Each pooled closed trade is bucketed by BTC trend regime at trade
ENTRY: BTC trailing-30d return (close at entry bar vs close 30d
earlier, from the candle cache) > +5% = up, < -5% = down, else
flat. Entries with no 30d lookback in cache are "unknown" —
reported, never gated, never clamped. Per regime: trades, win%,
net/gross/fees, PF, expectancy. PF is None (JSON-safe) when a
bucket has no losing trades. Diagnostic counterpart to batch 63's
failed trend_regime_gate. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_btc_trend_regime_split import risk as R

__all__ = ["regime_for_return", "trailing_returns", "bucket_stats",
           "analyze", "summary_lines"]

REGIMES = ("up", "down", "flat", "unknown")


def regime_for_return(ret) -> str:
    if ret is None or (isinstance(ret, float) and np.isnan(ret)):
        return "unknown"
    if ret > R.REGIME_UP_THRESHOLD:
        return "up"
    if ret < R.REGIME_DOWN_THRESHOLD:
        return "down"
    return "flat"


def trailing_returns(entry_t, btc_t, btc_close):
    """Trailing-30d BTC return per entry; NaN where the lookback
    bar is not in cache. Uses the last close at or before each
    timestamp (hourly bars, so exact when present)."""
    btc_t = np.asarray(btc_t, dtype=np.int64)
    btc_close = np.asarray(btc_close, dtype=float)
    out = []
    for t in np.asarray(entry_t, dtype=np.int64):
        i_now = int(np.searchsorted(btc_t, t, side="right")) - 1
        i_then = int(np.searchsorted(
            btc_t, t - R.REGIME_LOOKBACK_MS, side="right")) - 1
        if i_now < 0 or i_then < 0 or btc_close[i_then] <= 0:
            out.append(float("nan"))
        else:
            out.append(float(btc_close[i_now] / btc_close[i_then] - 1.0))
    return np.array(out, dtype=float)


def bucket_stats(net) -> dict:
    x = np.asarray(net, dtype=float)
    n = int(len(x))
    wins = float(x[x > 0].sum()) if n else 0.0
    losses = float(x[x < 0].sum()) if n else 0.0
    return {
        "trades": n,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "profit_factor": (wins / abs(losses)) if losses < 0 else None,
        "expectancy_usd": float(x.mean()) if n else 0.0,
    }


def analyze(trades: pd.DataFrame, btc_t, btc_close) -> dict:
    n = int(len(trades))
    x = trades["net_pnl"].to_numpy(float) if n else np.array([])
    regimes = {}
    if n:
        rets = trailing_returns(trades["entry_t"].to_numpy(np.int64),
                                btc_t, btc_close)
        labels = np.array([regime_for_return(r) for r in rets])
        for lab in REGIMES:
            mask = labels == lab
            stats = bucket_stats(x[mask])
            stats["gross_pnl_usd"] = float(
                trades["gross_pnl"].to_numpy(float)[mask].sum())
            stats["fees_usd"] = float(
                trades["fees_usd"].to_numpy(float)[mask].sum())
            known = rets[mask & ~np.isnan(rets)]
            stats["mean_trailing_30d_btc_return"] = (
                float(known.mean()) if len(known) else None)
            regimes[lab] = stats
    else:
        regimes = {lab: bucket_stats([]) for lab in REGIMES}
    gated = {k: regimes[k] for k in ("up", "down")}
    short = sorted(k for k, v in gated.items()
                   if v["trades"] < R.GATE_MIN_TRADES_PER_REGIME)
    failing = sorted(k for k, v in gated.items()
                     if v["trades"] >= R.GATE_MIN_TRADES_PER_REGIME
                     and v["expectancy_usd"] <= 0)
    passes = bool(not short and not failing)
    gate = {"min_trades_per_regime": R.GATE_MIN_TRADES_PER_REGIME,
            "up_trades": gated["up"]["trades"],
            "down_trades": gated["down"]["trades"],
            "up_expectancy_usd": gated["up"]["expectancy_usd"],
            "down_expectancy_usd": gated["down"]["expectancy_usd"],
            "short_regimes": short,
            "failing_regimes": failing,
            "passes": passes}
    if short:
        gate["reason"] = "gated regime with <30 trades"
    return {
        "trades": n,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "regimes": regimes,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    def pf(v):
        return "inf" if v is None else f"{v:.2f}"
    lines = [f"BTC-REGIME pooled n={a['trades']} "
             f"net=${a['net_pnl_usd']:.2f}"]
    for lab in REGIMES:
        s = a["regimes"][lab]
        lines.append(
            f"  {lab}: trades={s['trades']} "
            f"win%={100 * s['win_rate']:.1f} "
            f"net=${s['net_pnl_usd']:.2f} PF={pf(s['profit_factor'])} "
            f"expectancy=${s['expectancy_usd']:.2f}")
    lines.append(f"  gate up_exp=${a['gate']['up_expectancy_usd']:.2f} "
                 f"down_exp=${a['gate']['down_expectancy_usd']:.2f} "
                 f"short={a['gate']['short_regimes']} "
                 f"failing={a['gate']['failing_regimes']} "
                 f"passes={a['gate']['passes']}")
    return lines
