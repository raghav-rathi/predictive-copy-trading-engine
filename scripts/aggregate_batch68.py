#!/usr/bin/env python3
"""Batch-68 counted print: winner book counted ONCE.

Three of five batch-68 units are diagnostics on the
same dow+hammer trade set (forward_paper_v10 is a separate OOS
ledger; carry units separate funding books).
Counting each unit's rerun would multiply-count one book, so the
batch print is the pooled haircut book from
winner_pnl_concentration/results.json, cross-checked against the
dow_hammer_daily_correlation and
winner_entry_slippage_proxy baselines (carry_breakeven_drag is a
separate funding book).
Run from repo root after the unit runners.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pooled(slug):
    with open(os.path.join(ROOT, "strategies", slug, "results.json")) as f:
        return json.load(f)["books"]["haircut"]["combined"]


def main():
    base = pooled("winner_pnl_concentration")
    for slug in ("dow_hammer_daily_correlation",
                 "winner_entry_slippage_proxy"):
        other = pooled(slug)
        assert other["trades"] == base["trades"], slug
        assert abs(other["net_pnl_usd"] - base["net_pnl_usd"]) < 0.01, slug
        print(f"{slug}: pooled book matches to the cent")
    print(f"counted print: trades={base['trades']} "
          f"net=${base['net_pnl_usd']:.2f} gross=${base['gross_pnl_usd']:.2f} "
          f"fees=${base['total_fees_usd']:.2f} PF={base['profit_factor']:.2f} "
          f"win%={100 * base['win_rate']:.1f} exp=${base['expectancy_usd']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
