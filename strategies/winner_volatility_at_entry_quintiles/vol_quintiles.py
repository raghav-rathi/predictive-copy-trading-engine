"""Entry-volatility quintiles on the pooled dow+hammer book
(batch 80).

For each pooled closed trade, realized vol of its coin over the
trailing 72h before entry: stdev (ddof=1) of the 72 hourly log
returns ln(c_i/c_{i-1}) for bar times in [entry_t-72h, entry_t),
annualized x sqrt(24*365). Trades sorted by vol, split into
quintiles by trade count. Diagnostic only; gate in
CALIBRATION.md. Paper only, no network.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_volatility_at_entry_quintiles import risk as R

__all__ = ["trailing_vol", "attach_vol", "bucket_stats", "analyze",
           "summary_lines"]

HOUR_MS = 3_600_000
ANNUALIZE = math.sqrt(24 * 365)


def trailing_vol(t_ms, closes, entry_t, window_h=R.VOL_WINDOW_H):
    """Annualized trailing realized vol before entry, or None if
    the full window of hourly returns is not available.

    Returns are ln(c_i/c_{i-1}) for bar times t_i in
    [entry_t-window_h*h, entry_t): window_h returns, needing
    window_h+1 closes ending at the bar just before entry.
    Gaps (non-hourly spacing) also return None.
    """
    t = np.asarray(t_ms, dtype=np.int64)
    c = np.asarray(closes, dtype=float)
    hi = int(np.searchsorted(t, entry_t, side="left"))  # first >= entry
    lo = hi - (window_h + 1)
    if lo < 0:
        return None
    seg_t, seg_c = t[lo:hi], c[lo:hi]
    if len(seg_t) != window_h + 1 or np.any(np.diff(seg_t) != HOUR_MS):
        return None
    if seg_t[-1] != entry_t - HOUR_MS or np.any(seg_c <= 0):
        return None
    rets = np.diff(np.log(seg_c))
    return float(np.std(rets, ddof=1) * ANNUALIZE)


def attach_vol(trades: pd.DataFrame, candles: dict) -> pd.DataFrame:
    """Copy of trades with entry_vol_annualized (NaN if the full
    trailing window is unavailable). candles: coin -> DataFrame
    with columns t, c."""
    out = trades.copy()
    series = {coin: (df["t"].to_numpy(np.int64),
                     df["c"].to_numpy(float))
              for coin, df in candles.items()}
    vols = []
    for coin, entry_t in zip(out["coin"], out["entry_t"]):
        t, c = series[coin]
        v = trailing_vol(t, c, int(entry_t))
        vols.append(np.nan if v is None else v)
    out["entry_vol_annualized"] = vols
    return out


def bucket_stats(net) -> dict:
    x = np.asarray(net, dtype=float)
    n = int(len(x))
    gross_win = float(x[x > 0].sum()) if n else 0.0
    gross_loss = float(-x[x < 0].sum()) if n else 0.0
    return {
        "trades": n,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "profit_factor": (gross_win / gross_loss
                          if gross_loss > 0 else None),
    }


def analyze(trades: pd.DataFrame, candles: dict) -> dict:
    n = int(len(trades))
    tagged = attach_vol(trades, candles) if n else trades.copy()
    if n:
        included = tagged[tagged["entry_vol_annualized"].notna()]
        excluded = tagged[tagged["entry_vol_annualized"].isna()]
    else:
        included = excluded = tagged
    inc = included.sort_values("entry_vol_annualized",
                               kind="mergesort").reset_index(drop=True)
    n_inc = int(len(inc))
    total_net = float(inc["net_pnl"].sum()) if n_inc else 0.0

    quintiles = []
    if n_inc:
        for qi, idx in enumerate(
                np.array_split(np.arange(n_inc), R.N_QUINTILES), 1):
            sub = inc.iloc[idx]
            stats = bucket_stats(sub["net_pnl"].to_numpy(float))
            stats.update({
                "quintile": qi,
                "vol_min_annualized": float(
                    sub["entry_vol_annualized"].min()),
                "vol_max_annualized": float(
                    sub["entry_vol_annualized"].max()),
                "vol_median_annualized": float(
                    sub["entry_vol_annualized"].median()),
                "net_share_of_total": (
                    stats["net_pnl_usd"] / total_net
                    if total_net != 0 else None),
                "coin_mix": {str(k): int(v) for k, v in
                             sub["coin"].value_counts().items()},
                "underlying_mix": {
                    str(k): int(v) for k, v in
                    sub["underlying"].value_counts().items()}
                if "underlying" in sub else {},
            })
            quintiles.append(stats)

    top_share = (quintiles[-1]["net_share_of_total"]
                 if quintiles else None)
    n_positive = int(sum(1 for q in quintiles
                         if q["expectancy_usd"] > 0))
    share_ok = bool(top_share is not None
                    and top_share < R.GATE_MAX_TOP_QUINTILE_SHARE)
    passes = bool(n_inc >= R.GATE_MIN_TRADES and total_net > 0
                  and share_ok
                  and n_positive >= R.GATE_MIN_POSITIVE_QUINTILES)
    gate = {
        "top_quintile_net_share": top_share,
        "max_top_quintile_share": R.GATE_MAX_TOP_QUINTILE_SHARE,
        "positive_expectancy_quintiles": n_positive,
        "min_positive_quintiles": R.GATE_MIN_POSITIVE_QUINTILES,
        "included_trades": n_inc,
        "min_trades": R.GATE_MIN_TRADES,
        "passes": passes,
    }
    if n_inc < R.GATE_MIN_TRADES:
        gate["reason"] = "too few trades with full trailing window"
    elif total_net <= 0:
        gate["reason"] = "included total net <= 0; share meaningless"
    return {
        "trades": n,
        "included_trades": n_inc,
        "excluded_no_full_window": int(len(excluded)),
        "excluded_net_pnl_usd": (float(excluded["net_pnl"].sum())
                                 if len(excluded) else 0.0),
        "net_pnl_usd": float(trades["net_pnl"].sum()) if n else 0.0,
        "included_net_pnl_usd": total_net,
        "vol_definition": (
            f"stdev(ddof=1) of {R.VOL_WINDOW_H} hourly log returns "
            f"in [entry_t-{R.VOL_WINDOW_H}h, entry_t), annualized "
            "x sqrt(24*365)"),
        "quintiles": quintiles,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    lines = [
        f"VOL-QUINTILES pooled n={a['trades']} "
        f"included={a['included_trades']} "
        f"excluded_no_window={a['excluded_no_full_window']} "
        f"(excluded net=${a['excluded_net_pnl_usd']:.2f}) "
        f"included_net=${a['included_net_pnl_usd']:.2f}"]
    for q in a["quintiles"]:
        pf = ("inf" if q["profit_factor"] is None
              else f"{q['profit_factor']:.2f}")
        share = ("n/a" if q["net_share_of_total"] is None
                 else f"{100 * q['net_share_of_total']:.1f}%")
        lines.append(
            f"  Q{q['quintile']} vol_ann "
            f"[{q['vol_min_annualized']:.3f},"
            f"{q['vol_max_annualized']:.3f}] "
            f"med={q['vol_median_annualized']:.3f} "
            f"trades={q['trades']} win%={100 * q['win_rate']:.1f} "
            f"net=${q['net_pnl_usd']:.2f} share={share} PF={pf} "
            f"expectancy=${q['expectancy_usd']:.2f} "
            f"coins={q['coin_mix']}")
    g = a["gate"]
    lines.append(
        f"  gate: top_share={g['top_quintile_net_share']} "
        f"positive_quintiles={g['positive_expectancy_quintiles']}/5 "
        f"passes={g['passes']}")
    return lines
