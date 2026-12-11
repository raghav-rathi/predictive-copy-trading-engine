#!/usr/bin/env python3
"""Batch-62 counted-book aggregator.

Nine of ten units are diagnostics on the same dow+hammer trade set (or
separate carry/latency/forward ledgers), so the counted print is the
combined winner book exactly once, read from winner_subperiod's
results.json headline (haircut 9bp RT). Forward-paper OOS and carry are
reported alongside, never added to the counted print.

Usage (repo root): python3 scripts/aggregate_batch62.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(slug):
    with open(os.path.join(ROOT, "strategies", slug, "results.json")) as fh:
        return json.load(fh)


def main():
    head = load("winner_subperiod")["headline"]["haircut"]["combined"]
    print("counted book: dow+hammer combined, haircut 9bp RT, window "
          "[1773525600000, 1796997600000)")
    print(f"trades={head['trades']} win%={100*head['win_rate']:.1f} "
          f"net=${head['net_pnl_usd']:.2f} gross=${head['gross_pnl_usd']:.2f} "
          f"fees=${head['total_fees_usd']:.2f} PF={head['profit_factor']:.2f} "
          f"sharpe={head['sharpe']:.2f} maxDD={head['max_dd_pct']:.1f}% "
          f"expectancy=${head['expectancy_usd']:.2f}")
    assert abs(head["gross_pnl_usd"] - head["total_fees_usd"]
               - head["net_pnl_usd"]) < 0.01
    fwd = load("forward_paper_v4")["summary"]
    print("forward OOS (separate ledger):", json.dumps(fwd.get(
        "cumulative_oos", fwd), default=str)[:300])
    carry = load("carry_deployment")
    print("carry basket (separate book):", json.dumps(
        carry["basket"], default=str)[:300])
    print("gates: selection_correction FAIL, winner_subperiod PASS, "
          "winner_leave_one_out FAIL, volatility_regime_gate PASS, "
          "forward_paper_v4 ledger day4, execution_latency PASS, "
          "carry_deployment PASS, funding_overlay_winners FAIL, "
          "risk_sizing_kelly FAIL, drawdown_circuit_breaker PASS(fragile)")


if __name__ == "__main__":
    main()
