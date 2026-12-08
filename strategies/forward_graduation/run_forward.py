"""Daily maker-execution paper runner for the graduated winners.

Two modes (from the repo root):

Daily OOS run — replay fresh bars into the paper state file
(idempotent: re-running on the same bars changes nothing)::

    python3 strategies/forward_graduation/run_forward.py \\
        --as-of 2026-12-08

Replication check — re-run both strategies on the batch-59
window under the house harness + 9bp haircut model (the
batch-57 methodology) and under the ALO runner on the same
window, and print the comparison::

    python3 strategies/forward_graduation/run_forward.py --replicate \\
        --results-out strategies/forward_graduation/replication_results.json

Paper only. Nothing here touches live execution.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.forward_graduation import runner as R


def _fmt(summary: dict) -> str:
    pf = summary["profit_factor"]
    pf_s = "inf" if pf == float("inf") else f"{pf:.2f}"
    return (
        f"trades={summary['trades']} win%={100 * summary['win_rate']:.1f} "
        f"net=${summary['net_pnl_usd']:.2f} gross=${summary['gross_pnl_usd']:.2f} "
        f"fees=${summary['total_fees_usd']:.2f} PF={pf_s} "
        f"expectancy=${summary['expectancy_usd']:.2f} "
        f"sharpe={summary.get('sharpe', 0.0):.2f} "
        f"maxDD={summary.get('max_dd_pct', 0.0):.1f}%"
    )


def _fmt_stats(stats: dict) -> str:
    return (
        f"entries posted={stats['entries_posted']} filled={stats['entries_filled']} "
        f"cancelled={stats['entries_cancelled']} | exits posted={stats['exits_posted']} "
        f"filled={stats['exits_filled']} cancelled={stats['exits_cancelled']}"
    )


def _print_replication(rep: dict) -> None:
    print(f"replication window: {rep['window_start']} -> {rep['window_end']} "
          f"(exclusive), cost={rep['cost_model']} ({rep['round_trip_bp']:.0f}bp round trip)")
    for slug, views in rep["strategies"].items():
        h = views["house"]["combined"]
        a = views["alo"]["combined"]
        print(f"\n{slug}")
        print(f"  house (batch-57 method, next-open fills): {_fmt(h)}")
        print(f"  ALO   (limit fills, 6-bar window):        {_fmt(a)}")
        for coin in R.COINS:
            hc = views["house"]["per_coin"][coin]
            ac = views["alo"]["per_coin"][coin]
            print(f"    {coin}: house net=${hc['net_pnl_usd']:.2f} "
                  f"trades={hc['trades']} PF={hc['profit_factor']:.2f} | "
                  f"ALO net=${ac['summary']['net_pnl_usd']:.2f} "
                  f"trades={ac['summary']['trades']} "
                  f"PF={ac['summary']['profit_factor']:.2f} | {_fmt_stats(ac['stats'])}")
            if ac["open_position"] is not None:
                p = ac["open_position"]
                print(f"      ALO open at window end: {p['side']} "
                      f"entry ${p['entry_price']:.2f} since {p['entry_ts']} "
                      f"({p['bars_held']} bars), MTM ${p['mark_to_market_usd']:.2f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", default=None,
                    help="Run date, YYYY-MM-DD (UTC). Defaults to today.")
    ap.add_argument("--state", default=None,
                    help="Paper state file (default: "
                    "strategies/forward_graduation/paper_state.json).")
    ap.add_argument("--oos-start", default=R.OOS_START_ISO,
                    help="OOS slice start, ISO timestamp "
                    "(default 2026-12-07T14:00:00Z).")
    ap.add_argument("--replicate", action="store_true",
                    help="Run the batch-59 replication check instead of the daily OOS step.")
    ap.add_argument("--results-out", default=None,
                    help="Optional path to write the run summary as JSON.")
    args = ap.parse_args(argv)

    as_of = args.as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    repo_root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
    state_path = args.state or os.path.join(
        repo_root, "strategies", "forward_graduation", "paper_state.json")

    if args.replicate:
        rep = R.replicate_window()
        _print_replication(rep)
        if args.results_out:
            parent = os.path.dirname(os.path.abspath(args.results_out))
            os.makedirs(parent, exist_ok=True)
            with open(args.results_out, "w", encoding="utf-8") as fh:
                json.dump(rep, fh, indent=2, default=str)
            print(f"\nreplication results written to {args.results_out}")
        return 0

    oos_start_ms = int(datetime.strptime(
        args.oos_start, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)
    state = R.load_state(state_path)
    summary = R.run_oos_step(state, oos_start_ms=oos_start_ms, as_of=as_of)
    if summary["changed"]:
        R.save_state(state_path, state)
        print(f"state saved to {state_path}")
    else:
        print("no new bars — state unchanged (idempotent re-run)")

    print(f"forward graduation (maker ALO) as-of={as_of} "
          f"oos-start={summary['oos_start']} cost=maker_haircut (9bp round trip)")
    print(f"bars processed={summary['bars_processed']} "
          f"fills added={summary['fills_added']}")
    totals = R.state_totals(state)
    for slug in R.STRATEGIES:
        print(f"{slug}: {_fmt(totals['by_strategy'][slug])}")
    print(f"COMBINED (all time in state): {_fmt(totals['combined'])}")
    for key, book in sorted(totals["books"].items()):
        print(f"  {key}: equity=${book['equity']:.2f} fills={book['fills']} "
              f"{_fmt_stats(book['stats'])}")
    # Open positions are read from the STATE, not from this run's
    # per-book results: a no-op (idempotent re-run) processes no
    # bars but the book can still hold a position from an earlier run.
    open_books = [(k, b) for k, b in sorted(state["books"].items())
                  if b.get("position") is not None]
    if open_books:
        print("OPEN POSITIONS (not counted as fills):")
        for key, b in open_books:
            p = b["position"]
            print(f"  {b['strategy']} {b['coin']} {p['side']} "
                  f"entry ${p['entry']:.2f} qty {p['qty']:.4f} "
                  f"entry_t={p['entry_t']} stop ${p['stop']:.2f} "
                  f"exit_requested={p['exit_requested']} "
                  f"equity=${b['equity']:.2f}")
    else:
        print("no open positions")

    if args.results_out:
        parent = os.path.dirname(os.path.abspath(args.results_out))
        os.makedirs(parent, exist_ok=True)
        with open(args.results_out, "w", encoding="utf-8") as fh:
            json.dump({"summary": summary, "totals": totals}, fh, indent=2, default=str)
        print(f"results written to {args.results_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
