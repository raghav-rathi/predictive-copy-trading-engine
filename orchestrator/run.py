"""Command-line interface for the orchestrator.

Usage (from the repo root):

    python -m orchestrator.run plan --ledger AGENTS.md --candidates candidates.json
    python -m orchestrator.run record --ledger AGENTS.md --batch batch-57 \
        --date 2026-12-06 --commits 50 --strategies 8 --trades 7809 \
        --net -38150.17 --gross 8765.71 --fees 46915.87 --pf 0.82 \
        --winners "fourier_cycle,swing_index" --losers "arima_forecast" \
        --verdict "Fee-story batch; two HYPE-driven winners."
    python -m orchestrator.run summary --ledger AGENTS.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from orchestrator import ledger as ledger_mod
from orchestrator import plan as plan_mod


def _cmd_plan(args) -> int:
    records = ledger_mod.load_records(args.ledger)
    candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    ranked = plan_mod.plan_next(records, candidates)
    recent_counts = [r.get("commits", 0) for r in records[-3:]]
    target = plan_mod.pick_volume(recent_counts)

    print(f"Next-batch plan ({len(ranked)} candidates ranked, "
          f"{len(candidates) - len(ranked)} excluded as already shipped)")
    print(f"Volume target: {target} commits "
          f"(recent days: {recent_counts or 'none recorded'})")
    for rank, item in enumerate(ranked, 1):
        print(f"{rank:>2}. {item['slug']} [{item['family']}] "
              f"score {item['score']:+d} — {item['reason']}")
        if item["mechanism"]:
            print(f"     mechanism: {item['mechanism']}")
    return 0


def _cmd_record(args) -> int:
    record = {
        "batch": args.batch,
        "date": args.date,
        "commits": args.commits,
        "strategies": args.strategies,
        "trades": args.trades,
        "net_usd": args.net,
        "gross_usd": args.gross,
        "fees_usd": args.fees,
        "pf": args.pf,
        "winners": args.winners,
        "losers": args.losers,
        "verdict": args.verdict,
    }
    ledger_mod.append_record(args.ledger, record)
    print(f"Recorded {args.batch} in {args.ledger}")
    return 0


def _cmd_summary(args) -> int:
    records = ledger_mod.load_records(args.ledger)
    stats = ledger_mod.summarize(records)
    print(f"Batches recorded: {stats['total_batches']}")
    print(f"Total net PnL: ${stats['total_net_usd']:,.2f} "
          f"across {stats['total_trades']:,} trades")
    print(f"Net-positive batches: {stats['net_positive_batches']}")
    for key, label in (("best_batch_by_net", "Best by net"),
                       ("worst_batch_by_net", "Worst by net")):
        entry = stats[key]
        if entry:
            print(f"{label}: {entry['batch']} (${entry['net_usd']:,.2f})")
    for key, label in (("best_batch_by_per_trade", "Best per-trade"),
                       ("worst_batch_by_per_trade", "Worst per-trade")):
        entry = stats[key]
        if entry:
            print(f"{label}: {entry['batch']} "
                  f"(${entry['per_trade_usd']:,.2f}/trade)")
    tallies = stats["strategy_tallies"]
    if tallies:
        print("Strategy tallies (wins-losses):")
        for name in sorted(tallies):
            t = tallies[name]
            print(f"  {name}: {t['wins']}W-{t['losses']}L")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="orchestrator.run",
        description="Plan, record and summarize copy-engine experiment batches.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="Rank candidates and pick a volume target")
    p_plan.add_argument("--ledger", default="AGENTS.md")
    p_plan.add_argument("--candidates", required=True,
                          help="JSON file: list of {slug, family, mechanism}")
    p_plan.set_defaults(func=_cmd_plan)

    p_rec = sub.add_parser("record", help="Append a batch record to the ledger")
    p_rec.add_argument("--ledger", default="AGENTS.md")
    p_rec.add_argument("--batch", required=True)
    p_rec.add_argument("--date", required=True)
    p_rec.add_argument("--commits", required=True, type=int)
    p_rec.add_argument("--strategies", required=True, type=int)
    p_rec.add_argument("--trades", required=True, type=int)
    p_rec.add_argument("--net", required=True, type=float)
    p_rec.add_argument("--gross", required=True, type=float)
    p_rec.add_argument("--fees", required=True, type=float)
    p_rec.add_argument("--pf", required=True, type=float)
    p_rec.add_argument("--winners", default="")
    p_rec.add_argument("--losers", default="")
    p_rec.add_argument("--verdict", default="")
    p_rec.set_defaults(func=_cmd_record)

    p_sum = sub.add_parser("summary", help="Print aggregate ledger stats")
    p_sum.add_argument("--ledger", default="AGENTS.md")
    p_sum.set_defaults(func=_cmd_summary)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
