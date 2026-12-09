"""Daily strict-fill paper runner for the graduated winners (batch 60).

OOS day 2 — replay the fresh bars into this package's own state
file (``forward_week_ledger_v2.json``), seeded from batch 59's v1
state (read-only source), under the STRICT trade-through ALO fill
model and the 9bp maker-haircut cost model. Idempotent: re-running
on the same bars changes nothing.

Usage (from the repo root)::

    python3 strategies/forward_paper_v2/run_forward_v2.py \\
        --as-of 2026-12-09 --measure-latency \\
        --results-out strategies/forward_paper_v2/results.json

Options: ``--state PATH`` (default
``strategies/forward_paper_v2/forward_week_ledger_v2.json``),
``--seed-state PATH`` (default
``strategies/forward_graduation/paper_state.json`` — read-only),
``--oos-start`` (default 2026-12-07T14:00:00Z), ``--results-out
PATH`` (write the run summary as JSON), ``--measure-latency``
(run the WS/REST/clock measurement; needs network).

Paper only. Nothing here touches live execution.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.forward_paper_v2 import latency as LAT
from strategies.forward_paper_v2 import runner_v2 as R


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", default=None,
                    help="Run date, YYYY-MM-DD (UTC). Defaults to today.")
    ap.add_argument("--state", default=None,
                    help="v2 state file (default: "
                    "strategies/forward_paper_v2/forward_week_ledger_v2.json).")
    ap.add_argument("--seed-state", default=None,
                    help="v1 state file to seed from (read-only; default: "
                    "strategies/forward_graduation/paper_state.json).")
    ap.add_argument("--oos-start", default=R.OOS_START_ISO,
                    help="OOS slice start, ISO timestamp "
                    "(default 2026-12-07T14:00:00Z).")
    ap.add_argument("--results-out", default=None,
                    help="Optional path to write the run summary as JSON.")
    ap.add_argument("--measure-latency", action="store_true",
                    help="Measure WS/REST latency + clock offset (needs network).")
    args = ap.parse_args(argv)

    as_of = args.as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    repo_root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
    state_path = args.state or os.path.join(
        repo_root, "strategies", "forward_paper_v2",
        "forward_week_ledger_v2.json")

    if not os.path.exists(state_path):
        seed_path = args.seed_state or os.path.join(
            repo_root, "strategies", "forward_graduation",
            "paper_state.json")
        state = R.seed_state(seed_path)
        print(f"seeded v2 state from {seed_path} "
              f"(watermark t={state['seed_last_processed_t']})")
    else:
        state = R.load_state(state_path)

    oos_start_ms = int(datetime.strptime(
        args.oos_start, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)
    summary = R.run_oos_step(state, oos_start_ms=oos_start_ms, as_of=as_of)
    if summary["changed"]:
        R.save_state(state_path, state)
        print(f"state saved to {state_path}")
    else:
        print("no new bars — state unchanged (idempotent re-run)")

    print(f"forward paper v2 (strict ALO) as-of={as_of} "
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

    latency_report = None
    if args.measure_latency:
        latency_report = LAT.measure_all()
        print("\nLATENCY / CLOCK:")
        r = latency_report["rest"]
        print(f"  REST RTT median={r['rtt_ms']['median']}ms "
              f"(min={r['rtt_ms']['min']} max={r['rtt_ms']['max']})")
        print(f"  clock offset median={latency_report['clock_offset_s_median']}s "
              f"— {latency_report['clock_verdict']}")
        w = latency_report["ws"]
        print(f"  WS allMids subscribe->first-message median="
              f"{w['all_mids']['first_message_ms']['median']}ms")
        print(f"  WS BTC trades subscribe->first-trade median="
              f"{w['btc_trades']['first_data_ms']['median']}ms")
        c = latency_report["latest_btc_1h_candle"]
        print(f"  latest BTC 1h candle: {c.get('last_bar_iso')} "
              f"(age {c.get('age_s')}s)")

    if args.results_out:
        parent = os.path.dirname(os.path.abspath(args.results_out))
        os.makedirs(parent, exist_ok=True)
        with open(args.results_out, "w", encoding="utf-8") as fh:
            json.dump({"summary": summary, "totals": totals,
                       "latency": latency_report},
                      fh, indent=2, default=str)
        print(f"results written to {args.results_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
