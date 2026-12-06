"""Follower-gap ledger for the slow-copy book.

Per copied trade the ledger records:

* ``leader_edge_usd`` — the leader's gross edge on the fixed $1,000
  notional: side * (exit_px - entry_px) / entry_px * 1000.
* ``follower_net_usd`` — the follower's realized net on the same
  notional: side * (f_exit - f_entry) / f_entry * 1000, minus maker
  fees on filled legs. Entry-missed trades record 0 with the leader
  edge intact — they widen the gap by the full edge.
* ``gap_usd`` — leader edge minus follower net. Positive means the
  follower captured less than the leader (delay / misses / fees).

Summary statistics are medians over ALL copied trades (missed
trades included — they are the gap), plus filled-only medians for
diagnosis. The gate uses the all-trades median gap as a share of
the median leader edge per trade.
"""

from __future__ import annotations

import numpy as np

MIN_COPIED_TRADES = 100     # gate sample floor
MAX_MEDIAN_GAP_SHARE = 0.25  # median gap < 25% of median leader edge


def summarize(trades: list[dict]) -> dict:
    """Summarize the gap ledger over copied trades."""
    n = len(trades)
    if n == 0:
        return {
            "n": 0, "n_filled": 0, "n_entry_missed": 0, "n_exit_missed": 0,
            "median_gap_usd": None, "median_leader_edge_usd": None,
            "median_gap_share": None, "median_gap_filled_only_usd": None,
            "total_leader_edge_usd": 0.0, "total_follower_net_usd": 0.0,
            "book_net_usd": 0.0, "total_fees_usd": 0.0,
            "mean_leader_edge_usd": None, "mean_follower_net_usd": None,
        }
    gaps = np.array([t["gap_usd"] for t in trades], dtype=float)
    edges = np.array([t["leader_edge_usd"] for t in trades], dtype=float)
    filled = [t for t in trades if t["status"] == "filled"]
    filled_gaps = np.array([t["gap_usd"] for t in filled], dtype=float)
    median_gap = float(np.median(gaps))
    median_edge = float(np.median(edges))
    median_share = (
        (median_gap / median_edge) if median_edge > 0 else None
    )
    return {
        "n": n,
        "n_filled": len(filled),
        "n_entry_missed": sum(1 for t in trades if t["status"] == "entry-missed"),
        "n_exit_missed": sum(1 for t in trades if t["status"] == "exit-missed"),
        "median_gap_usd": median_gap,
        "median_leader_edge_usd": median_edge,
        "median_gap_share": median_share,
        "median_gap_filled_only_usd": (
            float(np.median(filled_gaps)) if len(filled_gaps) else None
        ),
        "total_leader_edge_usd": float(edges.sum()),
        "total_follower_net_usd": float(
            sum(t["follower_net_usd"] for t in trades)
        ),
        "book_net_usd": float(sum(t["follower_net_usd"] for t in trades)),
        "total_fees_usd": float(sum(t["fees_usd"] for t in trades)),
        "mean_leader_edge_usd": float(edges.mean()),
        "mean_follower_net_usd": float(
            np.mean([t["follower_net_usd"] for t in trades])
        ),
    }


def summarize_window(trades: list[dict], start_ms: int,
                     end_ms: int) -> dict:
    """Ledger summary for trades whose leader entry falls in a window."""
    sub = [t for t in trades if start_ms <= t["entry_ts_ms"] < end_ms]
    out = summarize(sub)
    out["window"] = (start_ms, end_ms)
    return out


def gate_verdict(summary: dict) -> dict:
    """Evaluate the ledger gate.

    PASS iff: >= 100 copied trades AND median gap < 25% of the
    median leader edge per trade AND book net-positive after fees.
    INCONCLUSIVE when the sample is below 100 trades. Anything else
    is FAIL, with reasons.
    """
    reasons: list[str] = []
    n = summary.get("n", 0)
    if n < MIN_COPIED_TRADES:
        return {
            "verdict": "INCONCLUSIVE",
            "reasons": [f"only {n} copied trades (< {MIN_COPIED_TRADES})"],
        }
    share = summary.get("median_gap_share")
    if share is None:
        reasons.append("median leader edge <= 0 (no edge to preserve)")
    elif share >= MAX_MEDIAN_GAP_SHARE:
        reasons.append(
            f"median gap {share:.1%} of leader edge "
            f"(>= {MAX_MEDIAN_GAP_SHARE:.0%})"
        )
    book_net = summary.get("book_net_usd", 0.0)
    if book_net <= 0:
        reasons.append(f"book net ${book_net:,.2f} after fees (not positive)")
    return {
        "verdict": "PASS" if not reasons else "FAIL",
        "reasons": reasons,
    }
