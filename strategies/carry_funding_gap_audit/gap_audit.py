"""Data-integrity audit of the funding cache (batch 77).

Every carry number in the ledger is computed from
data/funding/{BTC,ETH,HYPE}_1h.csv, usually after silent
dedup/sort/alignment. This audit looks at the RAW rows:
missing hours, duplicates, misaligned timestamps, zero
rates, stale identical-value runs, extremes. Gate in
CALIBRATION.md. Paper only, no trades.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_gap_audit import risk as R
from strategies.carry_funding_gap_audit.funding_loader import (
    load_funding_raw)

__all__ = ["longest_run", "audit_series", "run_audit",
           "summary_lines"]


def longest_run(t_ms, values, predicate):
    """Longest run of consecutive hours where predicate(value)
    holds (and, for stale runs, value equals the run's value
    is handled by the caller via equal-adjacent masking).

    Runs break on any time gap != 1h. Returns (length_hours,
    start_ms or None)."""
    t = np.asarray(t_ms, dtype=np.int64)
    v = np.asarray(values, dtype=float)
    best_len, best_start = 0, None
    cur_len, cur_start = 0, None
    for i in range(len(t)):
        contiguous = i > 0 and t[i] - t[i - 1] == R.HOUR_MS
        if predicate(v[i]) and (cur_len == 0 or contiguous):
            if cur_len == 0:
                cur_start = int(t[i])
            cur_len += 1
        elif predicate(v[i]):          # gap broke the run
            cur_len, cur_start = 1, int(t[i])
        else:
            cur_len, cur_start = 0, None
        if cur_len > best_len:
            best_len, best_start = cur_len, cur_start
    return best_len, best_start


def _stale_stats(t, rates):
    """Adjacent identical values on the deduped sorted series.
    A stale run of length L = L consecutive hourly rows with
    the identical rate. Returns (repeat_pairs, longest, start)."""
    if len(rates) < 2:
        return 0, len(rates), (int(t[0]) if len(t) else None)
    same = (rates[1:] == rates[:-1]) & (np.diff(t) == R.HOUR_MS)
    repeat_pairs = int(same.sum())
    best_len, best_start = 1, int(t[0])
    cur_len, cur_start = 1, int(t[0])
    for i, s in enumerate(same, start=1):
        if s:
            cur_len += 1
        else:
            cur_len, cur_start = 1, int(t[i])
        if cur_len > best_len:
            best_len, best_start = cur_len, cur_start
    return repeat_pairs, best_len, best_start


def audit_series(t_raw, rates_raw, start_ms=R.WINDOW_START_MS,
                 end_ms=R.WINDOW_END_MS):
    """Audit one coin's raw (t, rate) rows against the window."""
    t_raw = np.asarray(t_raw, dtype=np.int64)
    rates_raw = np.asarray(rates_raw, dtype=float)
    expected = int((end_ms - start_ms) // R.HOUR_MS)

    uniq, counts = np.unique(t_raw, return_counts=True)
    duplicate_rows = int(len(t_raw) - len(uniq))
    duplicated_stamps = int((counts > 1).sum())
    non_aligned = int((t_raw % R.HOUR_MS != 0).sum())

    expected_slots = start_ms + np.arange(expected) * R.HOUR_MS
    present = set(uniq.tolist())
    missing = [int(s) for s in expected_slots if int(s) not in present]
    # contiguous missing periods [start_ms, end_ms_excl, hours]
    periods = []
    for s in missing:
        if periods and s == periods[-1][1]:
            periods[-1][1] += R.HOUR_MS
            periods[-1][2] += 1
        else:
            periods.append([s, s + R.HOUR_MS, 1])
    longest_gap = max((p[2] for p in periods), default=0)

    # deduped, sorted, hour-aligned series for run statistics
    order = np.argsort(t_raw, kind="mergesort")
    t_sorted, r_sorted = t_raw[order], rates_raw[order]
    keep = np.ones(len(t_sorted), bool)
    keep[1:] = t_sorted[1:] != t_sorted[:-1]
    t, rates = t_sorted[keep], r_sorted[keep]
    aligned = t % R.HOUR_MS == 0
    t, rates = t[aligned], rates[aligned]

    zero_hours = int((rates == 0.0).sum())
    zero_len, zero_start = longest_run(t, rates, lambda v: v == 0.0)
    repeat_pairs, stale_len, stale_start = _stale_stats(t, rates)
    stale_rate = None
    if stale_start is not None and len(t):
        stale_rate = float(rates[np.searchsorted(t, stale_start)])

    return {
        "expected_slots": expected,
        "rows_present": int(len(t_raw)),
        "unique_timestamps": int(len(uniq)),
        "missing_hours": int(len(missing)),
        "missing_periods": [
            {"start_ms": p[0], "end_ms_exclusive": p[1], "hours": p[2]}
            for p in periods],
        "longest_gap_hours": int(longest_gap),
        "duplicate_rows": duplicate_rows,
        "duplicated_timestamps": duplicated_stamps,
        "non_hour_aligned_rows": non_aligned,
        "first_ms": int(t[0]) if len(t) else None,
        "last_ms": int(t[-1]) if len(t) else None,
        "zero_rate_hours": zero_hours,
        "longest_zero_run_hours": int(zero_len),
        "longest_zero_run_start_ms": zero_start,
        "stale_repeat_pairs": repeat_pairs,
        "longest_stale_run_hours": int(stale_len),
        "longest_stale_run_start_ms": stale_start,
        "longest_stale_run_rate": stale_rate,
        "min_rate": float(rates.min()) if len(rates) else None,
        "max_rate": float(rates.max()) if len(rates) else None,
        "extreme_hours_abs_gt_0p1pct": int(
            (np.abs(rates) > R.EXTREME_RATE).sum()),
    }


def run_audit(funding_dir=None):
    per_coin = {}
    for coin in R.COINS:
        t, r = (load_funding_raw(coin, funding_dir) if funding_dir
                else load_funding_raw(coin))
        per_coin[coin] = audit_series(t, r)
    total_missing = sum(per_coin[c]["missing_hours"] for c in R.COINS)
    total_dup = sum(per_coin[c]["duplicate_rows"] for c in R.COINS)
    max_stale = max(per_coin[c]["longest_stale_run_hours"]
                    for c in R.COINS)
    passes = bool(
        total_missing + total_dup
        <= R.GATE_MAX_MISSING_PLUS_DUPLICATES
        and max_stale <= R.GATE_MAX_STALE_RUN_HOURS)
    basket = {
        "expected_slots_per_coin":
            per_coin[R.COINS[0]]["expected_slots"],
        "total_rows_present": sum(per_coin[c]["rows_present"]
                                  for c in R.COINS),
        "total_missing_hours": int(total_missing),
        "total_duplicate_rows": int(total_dup),
        "total_non_hour_aligned_rows": sum(
            per_coin[c]["non_hour_aligned_rows"] for c in R.COINS),
        "total_zero_rate_hours": sum(
            per_coin[c]["zero_rate_hours"] for c in R.COINS),
        "total_stale_repeat_pairs": sum(
            per_coin[c]["stale_repeat_pairs"] for c in R.COINS),
        "max_longest_stale_run_hours": int(max_stale),
        "total_extreme_hours": sum(
            per_coin[c]["extreme_hours_abs_gt_0p1pct"]
            for c in R.COINS),
    }
    gate = {"missing_plus_duplicates": int(total_missing + total_dup),
            "max_allowed_missing_plus_duplicates":
                R.GATE_MAX_MISSING_PLUS_DUPLICATES,
            "max_stale_run_hours": int(max_stale),
            "max_allowed_stale_run_hours": R.GATE_MAX_STALE_RUN_HOURS,
            "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "per_coin": per_coin, "basket": basket, "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    lines = []
    for c in R.COINS:
        a = res["per_coin"][c]
        lines.append(
            f"{c} expected={a['expected_slots']} "
            f"rows={a['rows_present']} missing={a['missing_hours']} "
            f"longest_gap={a['longest_gap_hours']}h "
            f"dup={a['duplicate_rows']} "
            f"nonaligned={a['non_hour_aligned_rows']} "
            f"zero={a['zero_rate_hours']} "
            f"(longest {a['longest_zero_run_hours']}h) "
            f"stale_pairs={a['stale_repeat_pairs']} "
            f"longest_stale={a['longest_stale_run_hours']}h"
            f"@{a['longest_stale_run_rate']} "
            f"min={a['min_rate']:.3e} max={a['max_rate']:.3e} "
            f"extremes={a['extreme_hours_abs_gt_0p1pct']}")
    b = res["basket"]
    lines.append(
        f"BASKET missing={b['total_missing_hours']} "
        f"dup={b['total_duplicate_rows']} "
        f"max_stale={b['max_longest_stale_run_hours']}h "
        f"zero={b['total_zero_rate_hours']} "
        f"extremes={b['total_extreme_hours']}")
    return lines
