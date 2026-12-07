"""Validation-week driver: Dec 1-7, 2026 forward paper.

Runs the forward harness for BOTH variants (with and without the
cascade stand-aside overlay) over the first forward week
(2026-12-01 00:00 -> 2026-12-07 13:00 UTC, warmup from
2026-11-01), cross-checks the new replay engine against the house
backtest harness (``strategies/backtest.py run_backtest``) on the
same frames, and writes the combined results to
``forward_week_results.json`` next to this file.

IMPORTANT — overlap disclosure: this week overlaps the data the
two strategies were selected on (batch 57's A/B window ran
through 2026-12-06). This is a HARNESS validation — proof the
replay engine, cost model, ledger writer and daily CLI work and
agree with the house harness — NOT fresh out-of-sample evidence
for either strategy. The first genuinely out-of-sample week is
the one starting 2026-12-07.

Usage (from repo root):
    python3 strategies/forward_paper/validate_week.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.backtest import run_backtest
from strategies.execution_ab.cost_models import with_costs
from strategies.forward_paper.harness import (
    COST_MODEL,
    STRATEGIES,
    prepare_frame,
    replay_coin,
    run_window,
)

AS_OF = "2026-12-07"
WINDOW_DAYS = 7
WARMUP_FROM = "2026-11-01"
WARMUP_START_MS = 1793491200000  # 2026-11-01 00:00 UTC
WINDOW_START_MS = 1796083200000  # 2026-12-01 00:00 UTC
WINDOW_END_MS = 1796684400000    # 2026-12-07 23:00 UTC (data caps at 13:00)


def _cross_check(cascade: bool) -> dict:
    """Replay engine vs house backtest harness, same frames.

    run_backtest is run on the same full prepared frame with
    warmup=start_idx (so it also starts flat at the window) and
    the same haircut risk config; its trades are filtered to
    entries inside the window. Any difference is reported, not
    hidden — the two engines should agree exactly.
    """
    out = {}
    for slug, spec in STRATEGIES.items():
        risk = with_costs(spec["risk"], COST_MODEL)
        for coin in ("BTC", "ETH", "HYPE"):
            df = prepare_frame(coin, slug, cascade, WARMUP_START_MS,
                               WINDOW_END_MS)
            idx = df.index[df["t"] >= WINDOW_START_MS]
            start_idx = int(idx[0])
            mine = replay_coin(df, risk, coin, slug, start_idx, AS_OF, cascade)
            theirs = run_backtest(df, risk, coin=coin, interval="1h",
                                  warmup=start_idx, use_funding=False)
            tdf = theirs.trades
            if len(tdf):
                tdf = tdf[(tdf["entry_t"] >= WINDOW_START_MS)]
            my_net = round(sum(f["net_pnl_usd"] for f in mine["fills"]), 2)
            th_net = round(float(tdf["net_pnl"].sum()), 2) if len(tdf) else 0.0
            out[f"{slug}/{coin}"] = {
                "harness_trades": len(mine["fills"]),
                "backtest_trades": int(len(tdf)),
                "harness_net_usd": my_net,
                "backtest_net_usd": th_net,
                "agree": len(mine["fills"]) == len(tdf) and abs(my_net - th_net) < 0.01,
            }
    return out


def _strip(result: dict) -> dict:
    """Summary view of one run_window result (no per-fill dump)."""
    return {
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


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(here, "forward_week_results.json")

    print("=== forward week validation: 2026-12-01 -> 2026-12-07 ===")
    print("OVERLAP DISCLOSURE: this week overlaps the batch-57 A/B "
          "window (through 2026-12-06). Harness validation only, "
          "not fresh out-of-sample evidence.")
    results = {}
    for cascade in (False, True):
        label = "with_cascade" if cascade else "without_cascade"
        print(f"--- running {label} ---")
        res = run_window(as_of=AS_OF, window_days=WINDOW_DAYS,
                         warmup_from=WARMUP_FROM, cascade=cascade)
        results[label] = _strip(res)
        print(f"  combined: trades={res['combined']['trades']} "
              f"net=${res['combined']['net_pnl_usd']:.2f} "
              f"bars={res['bars_replayed']}")

    print("--- cross-check vs house backtest harness ---")
    checks = {}
    for cascade in (False, True):
        label = "with_cascade" if cascade else "without_cascade"
        checks[label] = _cross_check(cascade)
        for key, chk in checks[label].items():
            print(f"  {key} cascade={cascade}: harness "
                  f"{chk['harness_trades']} trades ${chk['harness_net_usd']:.2f} "
                  f"vs backtest {chk['backtest_trades']} trades "
                  f"${chk['backtest_net_usd']:.2f} agree={chk['agree']}")

    doc = {
        "as_of": AS_OF,
        "window": "2026-12-01 00:00 UTC -> 2026-12-07 13:00 UTC "
                  "(last cached bar; 158 bars/coin)",
        "warmup_from": WARMUP_FROM,
        "cost_model": COST_MODEL.name,
        "round_trip_bp": float(COST_MODEL.round_trip_bp),
        "overlap_disclosure": (
            "This week OVERLAPS the data the two strategies were "
            "selected on: batch 57's execution A/B window ran "
            "2026-03-14 -> 2026-12-06, and both strategies' own "
            "batch windows (dow through 2026-11-28, hammer through "
            "2026-12-01) end inside this week. These numbers are a "
            "HARNESS validation — the replay engine, cost model, "
            "ledger writer and daily CLI work and agree with the "
            "house backtest harness — NOT fresh out-of-sample "
            "evidence for either strategy. The first genuinely "
            "out-of-sample week starts 2026-12-07; judge the "
            "strategies on the weeks after this one."
        ),
        "without_cascade": results["without_cascade"],
        "with_cascade": results["with_cascade"],
        "cross_check_vs_house_harness": checks,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2)
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
