#!/usr/bin/env python3
"""Batch-74 counted print: winner book counted ONCE.

Four of seven batch-74 units are diagnostics on the same
dow+hammer trade set (forward_paper_v16 is a separate OOS
ledger; the two carry units are a separate funding book).
Counting each unit's rerun would multiply-count one book, so
the batch print is the pooled haircut book from
winner_median_expectancy/results.json, cross-checked against
the other winner diagnostics.
Run from repo root after the unit runners.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def pooled(slug):
    with open(os.path.join(ROOT, "strategies", slug, "results.json")) as f:
        return json.load(f)["books"]["haircut"]["combined"]
def main():
    base = pooled("winner_median_expectancy")
    for slug in ("winner_gini_concentration", "winner_coin_side_matrix",
                 "winner_consecutive_wins"):
        other = pooled(slug)
        assert other["trades"] == base["trades"], slug
        assert abs(other["net_pnl_usd"] - base["net_pnl_usd"]) < 0.01, slug
        print(f"{slug}: pooled book matches to the cent")
    print(f"counted print: trades={base['trades']} net=${base['net_pnl_usd']:.2f} "
          f"gross=${base['gross_pnl_usd']:.2f} fees=${base['total_fees_usd']:.2f} "
          f"PF={base['profit_factor']:.2f} win%={100*base['win_rate']:.1f} "
          f"exp=${base['expectancy_usd']:.2f}")
    return 0
if __name__ == "__main__":
    sys.exit(main())
