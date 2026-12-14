#!/usr/bin/env python3
"""Batch-65 counted print: winner book counted ONCE.

Five of six batch-65 units are diagnostics/gates on the same
dow+hammer trade set (forward_paper_v7 is a separate OOS ledger;
carry_funding_persistence a separate funding book). Counting each
unit's rerun would multiply-count one book, so the batch print is
the pooled haircut book from winner_hold_time/results.json,
cross-checked against winner_entry_hour and winner_exit_reason
baselines. Run from repo root after the unit runners.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pooled(slug):
    with open(os.path.join(ROOT, "strategies", slug, "results.json")) as f:
        return json.load(f)["books"]["haircut"]["combined"]


def main():
    base = pooled("winner_hold_time")
    for slug in ("winner_entry_hour", "winner_exit_reason"):
        try:
            other = pooled(slug)
        except (KeyError, FileNotFoundError):
            print(f"{slug}: no pooled book in results.json (skipped)")
            continue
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
