"""Daily strict-fill paper runner, OOS day 3 (batch 61).

Replays bars after the v2 watermark into v3's own state file
(seeded read-only from v2 on first run). Idempotent: re-running
on the same bars changes nothing and does not rewrite state.

Usage (repo root):
    python3 strategies/forward_paper_v3/run_forward_v3.py \
        --as-of 2026-12-10 \
        --results-out strategies/forward_paper_v3/results.json
Options: --state, --seed-state, --results-out,
--measure-latency (opt-in, needs network; OFF by default).
Paper only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.forward_paper_v3 import runner_v3 as R3  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--state", default=str(here / "forward_week_ledger_v3.json"))
    ap.add_argument("--seed-state", default=str(R3.V2_STATE_PATH))
    ap.add_argument("--results-out", default=str(here / "results.json"))
    ap.add_argument("--measure-latency", action="store_true",
                    help="Opt-in WS/REST latency probe (network). Off default.")
    args = ap.parse_args(argv)
    as_of = args.as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    state, seeded = R3.load_or_seed(args.state, args.seed_state)
    if seeded:
        print(f"seeded v3 state read-only from {args.seed_state} "
              f"(watermark t={state['seed_last_processed_t']})")
    result = R3.run_day3(state, as_of=as_of)
    if result["changed"] or seeded:
        R3.save_state(args.state, state)
        print(f"state saved to {args.state}")
    else:
        print("no new bars — state unchanged (idempotent re-run)")

    cum = result["cumulative_oos"]
    print(f"forward paper v3 OOS day {result['oos_day']} as-of={as_of} "
          f"oos-start={result['oos_start']} fill=strict_trade_through "
          f"cost=maker_haircut (9bp RT)")
    print(f"bars processed={result['bars_processed']} "
          f"fills added={result['fills_added']} "
          f"open positions={len(result['open_positions'])}")
    for key, b in sorted(result["per_book"].items()):
        print(f"  {key}: bars={b['bars']} fills_added={b['fills_added']} "
              f"equity=${b['equity']:.2f} last_t={b['last_processed_t']}")
    for p in result["open_positions"]:
        print(f"  OPEN {p['strategy']} {p['coin']} {p['side']} "
              f"entry=${p['entry']:.4f} qty={p['qty']:.4f} entry_t={p['entry_t']}")
    print(f"CUMULATIVE OOS since {result['oos_start']}: "
          f"trades={cum['trades']} net=${cum['net_pnl_usd']:.2f} "
          f"gross=${cum['gross_pnl_usd']:.2f} fees=${cum['total_fees_usd']:.2f} "
          f"win%={100 * cum['win_rate']:.1f}")
    gate = result["harness_gate"]
    print(f"HARNESS GATE: {'PASS' if gate['pass'] else 'FAIL'} "
          f"(idempotent={gate['idempotent_rerun']} "
          f"watermark_monotonic={gate['watermark_monotonic']}) — "
          f"PnL is evidence accumulation at n={cum['trades']}, not pass/fail.")

    latency = None
    if args.measure_latency:
        from strategies.forward_paper_v2 import latency as LAT
        latency = LAT.measure_all()
        print(f"latency clock offset median={latency['clock_offset_s_median']}s")

    if args.results_out:
        out = Path(args.results_out)
        os.makedirs(out.parent, exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"summary": result, "latency": latency}, fh, indent=2)
            fh.write("\n")
        print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
