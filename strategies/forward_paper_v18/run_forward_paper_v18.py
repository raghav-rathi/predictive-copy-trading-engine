"""Daily strict-fill paper runner, OOS day 18 (batch 76).

Replays bars after the v17 watermark into v18's own state file
(seeded read-only from v17 on first run). Idempotent: re-running
on the same bars changes nothing and does not rewrite state.

Usage (repo root):
    python3 strategies/forward_paper_v18/run_forward_paper_v18.py \
        --as-of 2026-12-24 \
        --results-out strategies/forward_paper_v18/results.json
Options: --state, --seed-state, --results-out. Paper only,
no network.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.forward_paper_v18 import runner_v18 as R18  # noqa: E402
from strategies.forward_paper_v18 import risk as RK  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--state", default=str(here / "forward_week_ledger_v18.json"))
    ap.add_argument("--seed-state", default=str(R18.V17_STATE_PATH))
    ap.add_argument("--results-out", default=str(here / "results.json"))
    args = ap.parse_args(argv)
    as_of = args.as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    state, seeded = R18.load_or_seed(args.state, args.seed_state)
    if seeded:
        print(f"seeded v18 state read-only from {args.seed_state} "
              f"(watermark t={state['seed_last_processed_t']})")
    result = R18.run_day18(state, as_of=as_of)
    if result["changed"] or seeded:
        R18.save_state(args.state, state)
        print(f"state saved to {args.state}")
    else:
        print("no new bars — state unchanged (idempotent re-run)")

    cum = result["cumulative_oos"]
    print(f"forward paper v18 OOS day {result['oos_day']} as-of={as_of} "
          f"oos-start={result['oos_start']} fill=strict_trade_through "
          f"cost=maker_haircut (9bp RT)")
    print(f"bars processed={result['bars_processed']} "
          f"closed fills added={result['fills_added']} "
          f"open positions={len(result['open_positions'])} "
          f"open MTM=${result['open_mtm_total_usd']:.2f}")
    for key, b in sorted(result["per_book"].items()):
        print(f"  {key}: bars={b['bars']} fills_added={b['fills_added']} "
              f"equity=${b['equity']:.2f} last_t={b['last_processed_t']}")
    for p in result["open_positions_mtm"]:
        print(f"  OPEN {p['strategy']} {p['coin']} {p['side']} "
              f"entry=${p['entry_price']:.4f} qty={p['qty']:.4f} "
              f"entry_t={p['entry_t']} MTM=${p['mark_to_market_usd']:.2f}")
    print(f"CUMULATIVE OOS since {result['oos_start']}: "
          f"trades={cum['trades']} net=${cum['net_pnl_usd']:.2f} "
          f"gross=${cum['gross_pnl_usd']:.2f} fees=${cum['total_fees_usd']:.2f} "
          f"win%={100 * cum['win_rate']:.1f}")
    gate = result["harness_gate"]
    print(f"HARNESS GATE: {'PASS' if gate['pass'] else 'FAIL'} "
          f"(idempotent={gate['idempotent_rerun']} "
          f"watermark_monotonic={gate['watermark_monotonic']}) — "
          f"{RK.GATE_NOTE}")

    if args.results_out:
        out = Path(args.results_out)
        os.makedirs(out.parent, exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"summary": result}, fh, indent=2)
            fh.write("\n")
        print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
