#!/usr/bin/env python3
"""Aggregate batch-61 combined print.

Batch 61 is a falsification batch: five of six units are diagnostics
on the same dow+hammer trade set (winner_placebo, cascade_placebo,
cost_breakeven, carry_frontier scan, forward_paper_v3 OOS replay).
Counting more than one would double-count identical trades, so the
counted book is portfolio_overlay's equal-weight baseline ONLY
(348 closed trades, haircut 9bp RT). Its net is a re-run of the
registry winners on the extended window, NOT new alpha — the same
disclosure as batches 57-60 overlay prints. Carry frontier cells and
forward-paper OOS fills are excluded (scan / replay precedents).

Usage: python3 scripts/aggregate_batch61.py
"""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")


def main():
    with open(os.path.join(ROOT, "strategies/portfolio_overlay/results.json")) as fh:
        b = json.load(fh)["baseline"]
    print(f"counted book: portfolio_overlay baseline")
    print(f"trades={b['trades']} wins={b['wins']} win%={100*b['win_rate']:.1f} "
          f"net=${b['net']:.2f} gross=${b['gross']:.2f} fees=${b['fees']:.2f} "
          f"PF={b['PF']:.2f} expectancy=${b['net']/b['trades']:.2f}")
    assert abs(b["gross"] - b["fees"] - b["net"]) < 0.01
    print("gross - fees = net: OK")


if __name__ == "__main__":
    main()
