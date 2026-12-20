"""Funding-income tail concentration for carry (batch 71).

Headline carry APR could be a tail lottery: a few extreme
funding hours paying most of the income, so a holder who
misses / is stopped out of those hours earns far less. This
unit measures what share of total net funding income the top
1%/5%/10% of hours contribute, per coin and for the basket,
plus the symmetric negative tail. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_tail_events import risk as R
from strategies.carry_funding_tail_events.funding_loader import load_aligned

__all__ = ["analyze_series", "tail_shares", "run_audit",
           "summary_lines"]


def _apr(rate):
    return float(rate * R.HOURS_PER_YEAR * 100.0)


def tail_shares(rates, pcts=R.TAIL_PCTS):
    """Shares of net income from top/bottom pct of hours.

    Top share = sum of the largest k hours / sum of all hours
    (net income; can exceed 1 if negatives offset). Bottom
    share likewise for the most negative k hours (<= 0 when
    those hours are negative). Also top share of gross
    positive income only. k = max(1, round(pct * n)).
    """
    r = np.asarray(rates, dtype=float)
    n = len(r)
    total = float(r.sum())
    gross_pos = float(r[r > 0].sum())
    srt = np.sort(r)               # ascending
    out = {}
    for p in pcts:
        k = max(1, int(round(p * n)))
        top = float(srt[-k:].sum())
        bottom = float(srt[:k].sum())
        key = f"top_{int(round(p * 100))}pct"
        out[key] = {
            "hours": k,
            "share_of_net": top / total if total else 0.0,
            "share_of_gross_positive":
                top / gross_pos if gross_pos else 0.0,
            "mean_rate_apr_pct": _apr(top / k),
        }
        out[f"bottom_{int(round(p * 100))}pct"] = {
            "hours": k,
            "share_of_net": bottom / total if total else 0.0,
            "mean_rate_apr_pct": _apr(bottom / k),
        }
    return out


def analyze_series(label, rates, notional_usd=R.NOTIONAL_USD):
    r = np.asarray(rates, dtype=float)
    return {
        "label": label,
        "hours": int(len(r)),
        "apr_pct": _apr(r.mean()) if len(r) else 0.0,
        "net_income_usd": float(r.sum() * notional_usd),
        "gross_positive_usd":
            float(r[r > 0].sum() * notional_usd),
        "gross_negative_usd":
            float(r[r < 0].sum() * notional_usd),
        "positive_hour_share":
            float((r > 0).mean()) if len(r) else 0.0,
        "tails": tail_shares(r),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {c: analyze_series(c, rates[:, i])
                for i, c in enumerate(R.COINS)}
    basket = analyze_series("BASKET", rates.mean(axis=1),
                            notional_usd=R.NOTIONAL_USD * len(R.COINS))
    share = basket["tails"]["top_5pct"]["share_of_net"]
    gate = {"basket_top5pct_share_of_net": share,
            "max_top5pct_share_of_net":
                R.GATE_MAX_BASKET_TOP5_SHARE,
            "passes": bool(share <= R.GATE_MAX_BASKET_TOP5_SHARE)}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    lines = []
    for label, a in list(res["per_coin"].items()) + [("BASKET", res["basket"])]:
        t = a["tails"]
        lines.append(
            f"TAIL {label}: apr={a['apr_pct']:.2f}% "
            f"net=${a['net_income_usd']:.0f} "
            f"top1%={100 * t['top_1pct']['share_of_net']:.1f}% "
            f"top5%={100 * t['top_5pct']['share_of_net']:.1f}% "
            f"top10%={100 * t['top_10pct']['share_of_net']:.1f}% "
            f"(of net) top5Gross="
            f"{100 * t['top_5pct']['share_of_gross_positive']:.1f}% "
            f"bottom5%={100 * t['bottom_5pct']['share_of_net']:.1f}% "
            f"bottom1%={100 * t['bottom_1pct']['share_of_net']:.1f}%")
    return lines
