"""Entry-funding splits on the pooled dow+hammer book (batch 80).

Each pooled closed trade is labelled with its coin's funding rate
at the entry hour (exact t == entry_t, else last rate <= entry
within 1h). Splits by sign, by tercile, and by receive/pay side.
Also the hypothetical funding accrual over each hold
(entry_t < t <= exit_t, entry notional, signed) vs actual net —
the book runs use_funding=False. Diagnostic only; gate in
CALIBRATION.md. Paper only, no network.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_funding_at_entry_split import risk as R

__all__ = ["funding_at_entry", "funding_accrual_usd", "attach_funding",
           "bucket_stats", "analyze", "summary_lines"]


def funding_at_entry(t_ms, rates, entry_t,
                     tolerance_ms=R.FUNDING_LOOKUP_TOLERANCE_MS):
    """Rate at entry hour: exact match, else last rate at or
    before entry within tolerance; None if unavailable."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    i = int(np.searchsorted(t, entry_t, side="right")) - 1
    if i < 0 or entry_t - t[i] > tolerance_ms:
        return None
    return float(r[i])


def funding_accrual_usd(t_ms, rates, entry_t, exit_t, side,
                        notional_usd):
    """Hypothetical signed funding PnL over the hold: rates with
    entry_t < t <= exit_t; longs pay positive funding, shorts
    receive it. Returns (usd, n_hours_with_rate)."""
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    lo = int(np.searchsorted(t, entry_t, side="right"))
    hi = int(np.searchsorted(t, exit_t, side="right"))
    total = float(r[lo:hi].sum())
    usd = -total * notional_usd if side == "long" else total * notional_usd
    return float(usd), int(hi - lo)


def receive_pay_label(side, rate):
    if rate is None or (isinstance(rate, float) and np.isnan(rate)):
        return "unknown"
    if rate == 0:
        return "neutral_zero_funding"
    pays = (side == "long") == (rate > 0)
    return "pays_funding" if pays else "receives_funding"


def attach_funding(trades: pd.DataFrame, funding: dict) -> pd.DataFrame:
    """Copy of trades with entry_funding_rate (NaN if unavailable)
    and hypothetical funding_accrual_usd / accrual_hours.
    funding: coin -> DataFrame with columns t, funding_rate."""
    out = trades.copy()
    series = {coin: (df["t"].to_numpy(np.int64),
                     df["funding_rate"].to_numpy(float))
              for coin, df in funding.items()}
    entry_rates, accruals, hours = [], [], []
    for row in out.itertuples():
        t, r = series[row.coin]
        rate = funding_at_entry(t, r, int(row.entry_t))
        entry_rates.append(np.nan if rate is None else rate)
        notional = float(row.entry_px) * float(row.qty)
        usd, h = funding_accrual_usd(t, r, int(row.entry_t),
                                     int(row.exit_t), row.side,
                                     notional)
        accruals.append(usd)
        hours.append(h)
    out["entry_funding_rate"] = entry_rates
    out["funding_accrual_usd"] = accruals
    out["funding_accrual_hours"] = hours
    out["notional_usd"] = (out["entry_px"].astype(float)
                           * out["qty"].astype(float))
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


def _labelled_buckets(tagged, labels, order):
    buckets = []
    for label in order:
        sub = tagged[np.asarray(labels) == label]
        if len(sub) == 0 and label == "zero_funding":
            continue
        stats = bucket_stats(sub["net_pnl"].to_numpy(float))
        stats["bucket"] = label
        if len(sub):
            stats["entry_funding_rate_min"] = float(
                sub["entry_funding_rate"].min())
            stats["entry_funding_rate_max"] = float(
                sub["entry_funding_rate"].max())
            stats["entry_funding_rate_median"] = float(
                sub["entry_funding_rate"].median())
            stats["hypothetical_funding_accrual_usd"] = float(
                sub["funding_accrual_usd"].sum())
        buckets.append(stats)
    return buckets


def analyze(trades: pd.DataFrame, funding: dict) -> dict:
    n = int(len(trades))
    tagged = attach_funding(trades, funding) if n else trades.copy()
    if n:
        known = tagged[tagged["entry_funding_rate"].notna()].copy()
        unknown = tagged[tagged["entry_funding_rate"].isna()]
    else:
        known = unknown = tagged
    n_known = int(len(known))

    sign_labels = np.where(known["entry_funding_rate"] > 0,
                           "positive_funding",
                           np.where(known["entry_funding_rate"] < 0,
                                    "negative_funding", "zero_funding"))
    by_sign = _labelled_buckets(
        known, sign_labels,
        ["positive_funding", "negative_funding", "zero_funding"])

    rp_labels = [receive_pay_label(s, r) for s, r in
                 zip(known["side"], known["entry_funding_rate"])]
    by_receive_pay = _labelled_buckets(
        known, rp_labels,
        ["receives_funding", "pays_funding", "neutral_zero_funding"])

    terciles = []
    if n_known:
        srt = known.sort_values("entry_funding_rate",
                                kind="mergesort").reset_index(drop=True)
        for ti, idx in enumerate(
                np.array_split(np.arange(n_known), R.N_TERCILES), 1):
            sub = srt.iloc[idx]
            stats = bucket_stats(sub["net_pnl"].to_numpy(float))
            stats.update({
                "bucket": f"tercile_{ti}",
                "entry_funding_rate_min": float(
                    sub["entry_funding_rate"].min()),
                "entry_funding_rate_max": float(
                    sub["entry_funding_rate"].max()),
                "entry_funding_rate_median": float(
                    sub["entry_funding_rate"].median()),
                "hypothetical_funding_accrual_usd": float(
                    sub["funding_accrual_usd"].sum()),
            })
            terciles.append(stats)

    # Hypothetical accrual over ALL pooled trades (entry-rate
    # availability not required for the accrual itself).
    accrual_total = (float(tagged["funding_accrual_usd"].sum())
                     if n else 0.0)
    notional_total = (float(tagged["notional_usd"].sum())
                      if n else 0.0)
    accrual = {
        "hypothetical_funding_pnl_usd": accrual_total,
        "per_trade_usd": accrual_total / n if n else 0.0,
        "bp_of_entry_notional_per_trade": (
            1e4 * accrual_total / notional_total
            if notional_total else None),
        "total_entry_notional_usd": notional_total,
        "actual_net_pnl_usd": (float(trades["net_pnl"].sum())
                               if n else 0.0),
        "net_if_funding_charged_usd": (
            float(trades["net_pnl"].sum()) + accrual_total
            if n else 0.0),
        "accrual_hours_total": (int(tagged["funding_accrual_hours"].sum())
                                if n else 0),
        "convention": "rates with entry_t < t <= exit_t, entry "
                      "notional, long pays positive funding",
        "batch66_crosscheck": "funding_cost_audit found "
                              "-0.34bp/trade drag",
    }

    sign_map = {b["bucket"]: b for b in by_sign}
    pos = sign_map.get("positive_funding")
    neg = sign_map.get("negative_funding")
    passes = bool(
        pos and neg
        and pos["trades"] >= R.GATE_MIN_BUCKET_TRADES
        and neg["trades"] >= R.GATE_MIN_BUCKET_TRADES
        and pos["expectancy_usd"] > 0
        and neg["expectancy_usd"] > 0)
    gate = {
        "positive_funding_trades": pos["trades"] if pos else 0,
        "negative_funding_trades": neg["trades"] if neg else 0,
        "positive_funding_expectancy_usd":
            pos["expectancy_usd"] if pos else None,
        "negative_funding_expectancy_usd":
            neg["expectancy_usd"] if neg else None,
        "min_bucket_trades": R.GATE_MIN_BUCKET_TRADES,
        "passes": passes,
    }
    if not (pos and neg):
        gate["reason"] = "a funding-sign bucket is missing"
    elif min(pos["trades"], neg["trades"]) < R.GATE_MIN_BUCKET_TRADES:
        gate["reason"] = "a funding-sign bucket has <30 trades"
    return {
        "trades": n,
        "known_entry_funding_trades": n_known,
        "unknown_entry_funding_trades": int(len(unknown)),
        "net_pnl_usd": float(trades["net_pnl"].sum()) if n else 0.0,
        "by_sign": by_sign,
        "by_tercile": terciles,
        "by_receive_pay": by_receive_pay,
        "funding_accrual": accrual,
        "gate": gate,
    }


def _bucket_line(prefix, b):
    pf = ("inf" if b["profit_factor"] is None
          else f"{b['profit_factor']:.2f}")
    return (f"  {prefix} {b['bucket']}: trades={b['trades']} "
            f"win%={100 * b['win_rate']:.1f} "
            f"net=${b['net_pnl_usd']:.2f} PF={pf} "
            f"expectancy=${b['expectancy_usd']:.2f}")


def summary_lines(a: dict) -> list:
    lines = [f"FUNDING-SPLIT pooled n={a['trades']} "
             f"known={a['known_entry_funding_trades']} "
             f"unknown={a['unknown_entry_funding_trades']} "
             f"net=${a['net_pnl_usd']:.2f}"]
    lines += [_bucket_line("sign", b) for b in a["by_sign"]]
    lines += [_bucket_line("tercile", b) for b in a["by_tercile"]]
    lines += [_bucket_line("receive/pay", b)
              for b in a["by_receive_pay"]]
    ac = a["funding_accrual"]
    bp = ac["bp_of_entry_notional_per_trade"]
    lines.append(
        f"  hypothetical funding accrual=${ac['hypothetical_funding_pnl_usd']:.2f} "
        f"per_trade=${ac['per_trade_usd']:.2f} "
        f"bp/notional/trade={'n/a' if bp is None else f'{bp:.3f}'} "
        f"net_if_charged=${ac['net_if_funding_charged_usd']:.2f} "
        f"vs actual net=${ac['actual_net_pnl_usd']:.2f}")
    lines.append(f"  gate: passes={a['gate']['passes']} {a['gate']}")
    return lines
