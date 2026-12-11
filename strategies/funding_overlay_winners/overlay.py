"""Funding-at-entry overlay diagnostic for dow+hammer (batch 62).

Joins the hourly funding rate stamped at each closed trade's entry
hour (exact timestamp match, no future hours) to the winner_placebo
trade extraction (haircut 9bp RT, funding excluded from net), then:

  * splits expectancy by funding sign vs position side
    (receiving / paying <= threshold / paying > threshold);
  * tests the pre-registered gated book: drop entries paying
    > 0.001%/hr against the position at entry.

DIAGNOSTIC ONLY: gated numbers drop closed trades post hoc — no
re-simulation, no freed-slot re-entry, no sizing change — and must
not be double-counted as a batch strategy result. Gate
(pre-registered in CALIBRATION.md): PASS only if gated net AND
gated expectancy both exceed ungated, combined book. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.funding_overlay_winners import risk as R


def paid_rate(side: str, funding_rate: float) -> float:
    """Funding paid against the position per hour; >0 = paying.

    Positive funding: longs pay shorts. Long pays +rate, short
    pays -rate.
    """
    return float(funding_rate) if side == "long" else -float(funding_rate)


def bucket(paid: float, threshold: float = R.PAID_THRESHOLD_PER_HOUR) -> str:
    if paid < 0:
        return "receiving"
    if paid > threshold:
        return "paying_above_threshold"
    return "paying_at_or_below_threshold"


def annotate_trades(trades: pd.DataFrame, funding_by_coin: dict,
                    hour_offset: int = 0) -> pd.DataFrame:
    """Add entry funding, paid rate, bucket, hold-funding estimate.

    funding_by_coin: {coin: (t_ms array, rate array)}.
    hour_offset=0 joins t == entry_t (primary); -1 joins the prior
    hour (sensitivity). Missing exact stamps stay NaN (counted,
    never forward-filled). Hold funding sums rates stamped in
    (entry_t, exit_t] x entry notional, signed to the position;
    supplementary, never added to net_pnl.
    """
    df = trades.copy()
    entry_funding, hold_funding = [], []
    lookup = {c: (np.asarray(t, dtype=np.int64), np.asarray(r, dtype=float))
              for c, (t, r) in funding_by_coin.items()}
    for _, tr in df.iterrows():
        t, r = lookup[tr["coin"]]
        target = int(tr["entry_t"]) + hour_offset * R.HOUR_MS
        idx = int(np.searchsorted(t, target))
        entry_funding.append(float(r[idx]) if idx < len(t) and t[idx] == target
                             else np.nan)
        lo = int(np.searchsorted(t, int(tr["entry_t"]), side="right"))
        hi = int(np.searchsorted(t, int(tr["exit_t"]), side="right"))
        notional = float(tr["entry_px"]) * float(tr["qty"])
        signed = -r[lo:hi].sum() if tr["side"] == "long" else r[lo:hi].sum()
        hold_funding.append(float(signed * notional))
    df["entry_funding_rate"] = entry_funding
    df["paid_rate_per_hour"] = [paid_rate(s, f) if np.isfinite(f) else np.nan
                                for s, f in zip(df["side"], entry_funding)]
    df["funding_bucket"] = [bucket(p) if np.isfinite(p) else "missing"
                            for p in df["paid_rate_per_hour"]]
    df["est_hold_funding_usd"] = hold_funding
    return df


def summarise(trades: pd.DataFrame) -> dict:
    """Trade-pool metrics; max DD on cumulative net sorted by exit."""
    n = len(trades)
    if n == 0:
        return {"trades": 0, "net_pnl_usd": 0.0, "gross_pnl_usd": 0.0,
                "fees_usd": 0.0, "win_rate": 0.0, "expectancy_usd": 0.0,
                "profit_factor": 0.0, "max_dd_usd": 0.0,
                "est_hold_funding_usd": 0.0}
    net = trades["net_pnl"].to_numpy(float)
    ordered = trades.sort_values("exit_t")["net_pnl"].to_numpy(float)
    cum = np.concatenate([[0.0], np.cumsum(ordered)])
    gross_win = float(net[net > 0].sum())
    gross_loss = float(-net[net <= 0].sum())
    return {
        "trades": int(n),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "fees_usd": float(trades["fees_usd"].sum()),
        "win_rate": float((net > 0).mean()),
        "expectancy_usd": float(net.mean()),
        "profit_factor": (gross_win / gross_loss if gross_loss > 0
                          else float("inf") if gross_win > 0 else 0.0),
        "max_dd_usd": float((cum - np.maximum.accumulate(cum)).min()),
        "est_hold_funding_usd": float(trades["est_hold_funding_usd"].sum())
        if "est_hold_funding_usd" in trades else 0.0,
    }


def gated(trades: pd.DataFrame) -> pd.DataFrame:
    """Drop entries paying above the pre-registered threshold."""
    return trades[trades["funding_bucket"] != "paying_above_threshold"]


def evaluate_gate(ungated: dict, gated_summary: dict) -> dict:
    cond_net = bool(gated_summary["net_pnl_usd"] > ungated["net_pnl_usd"])
    cond_exp = bool(gated_summary["expectancy_usd"] > ungated["expectancy_usd"])
    return {
        "gated_net_gt_ungated": cond_net,
        "gated_expectancy_gt_ungated": cond_exp,
        "passes": bool(cond_net and cond_exp),
    }


def analyse(trades: pd.DataFrame) -> dict:
    """Ungated vs gated + bucket splits for an annotated trade pool."""
    buckets = {}
    for name in ("receiving", "paying_at_or_below_threshold",
                 "paying_above_threshold", "missing"):
        sub = trades[trades["funding_bucket"] == name]
        buckets[name] = summarise(sub)
    ungated, gated_summary = summarise(trades), summarise(gated(trades))
    return {"ungated": ungated, "gated": gated_summary, "buckets": buckets,
            "gate": evaluate_gate(ungated, gated_summary)}
