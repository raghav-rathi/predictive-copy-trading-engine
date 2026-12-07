"""Daily forward-paper runner for the graduated registry winners.

Replays ``day_of_week_effect`` + ``hammer`` bar-by-bar for the
window ending ``--as-of``, under the maker-with-adverse-selection-
haircut cost model (9bp round trip), and appends each completed
paper fill to the JSON ledger at ``--out`` (idempotent: re-running
the same window adds nothing). Prints per-strategy and combined
paper results, plus any positions still open at the window end.

Daily usage (from repo root), e.g. every morning for yesterday::

    python3 strategies/forward_paper/run_forward.py \\
        --as-of 2026-12-07 \\
        --out strategies/forward_paper/forward_ledger.json

With the cascade stand-aside overlay (entries vetoed 6 bars after
a cascade bar)::

    python3 strategies/forward_paper/run_forward.py \\
        --as-of 2026-12-07 --cascade \\
        --out strategies/forward_paper/forward_ledger_cascade.json

Paper only. Nothing here touches live execution.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.forward_paper.harness import append_fills, run_window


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", required=True,
                    help="Last date of the window, YYYY-MM-DD (UTC).")
    ap.add_argument("--out", required=True,
                    help="JSON ledger file to append paper fills to.")
    ap.add_argument("--cascade", action="store_true",
                    help="Apply the cascade_standaside entry veto.")
    ap.add_argument("--window-days", type=int, default=7,
                    help="Window length in days ending at --as-of (default 7).")
    ap.add_argument("--warmup-from", default="2026-11-01",
                    help="Warmup bars start date, YYYY-MM-DD (default 2026-11-01).")
    ap.add_argument("--results-out", default=None,
                    help="Optional path to write the run summary as JSON.")
    args = ap.parse_args(argv)

    result = run_window(as_of=args.as_of, window_days=args.window_days,
                        warmup_from=args.warmup_from, cascade=args.cascade)

    written = append_fills(args.out, result["fills"])

    print(f"forward paper as-of={args.as_of} window={args.window_days}d "
          f"cascade={args.cascade} cost={result['cost_model']} "
          f"({result['round_trip_bp']:.0f}bp round trip)")
    print(f"window: {result['window_start']} -> {result['window_end_requested']} "
          f"(last cached bar caps the end); warmup from {result['warmup_from']}; "
          f"bars replayed={result['bars_replayed']}")
    for slug, res in result["strategies"].items():
        print(f"{slug}: {_fmt(res['combined'])}")
        for coin, pc in res["per_coin"].items():
            print(f"  {coin}: {_fmt(pc['summary'])} "
                  f"bars={pc['bars_replayed']}")
    print(f"COMBINED: {_fmt(result['combined'])} "
          f"start=${result['combined']['start_equity']:.2f} "
          f"end=${result['combined']['end_equity']:.2f}")
    if result["open_positions"]:
        print("OPEN POSITIONS at window end (not counted as fills):")
        for p in result["open_positions"]:
            print(f"  {p['strategy']} {p['coin']} {p['side']} "
                  f"entry ${p['entry_price']:.2f} qty {p['qty']:.4f} "
                  f"since {p['entry_ts']} ({p['bars_held']} bars), "
                  f"stop ${p['stop']:.2f}, MTM ${p['mark_to_market_usd']:.2f}")
    print(f"ledger {args.out}: +{written['added']} fills, "
          f"{written['skipped']} duplicates skipped, {written['total']} total")

    if args.results_out:
        parent = os.path.dirname(os.path.abspath(args.results_out))
        os.makedirs(parent, exist_ok=True)
        summary = {
            "as_of": result["as_of"],
            "window_days": result["window_days"],
            "window_start": result["window_start"],
            "window_end_requested": result["window_end_requested"],
            "warmup_from": result["warmup_from"],
            "cascade": result["cascade"],
            "cost_model": result["cost_model"],
            "round_trip_bp": result["round_trip_bp"],
            "bars_replayed": result["bars_replayed"],
            "strategies": {
                slug: {
                    "combined": res["combined"],
                    "per_coin": {coin: pc["summary"]
                                 for coin, pc in res["per_coin"].items()},
                    "bars_replayed": res["bars_replayed"],
                }
                for slug, res in result["strategies"].items()
            },
            "combined": result["combined"],
            "open_positions": result["open_positions"],
            "fills": result["fills"],
        }
        with open(args.results_out, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        print(f"results written to {args.results_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
