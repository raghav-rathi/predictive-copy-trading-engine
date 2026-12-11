"""Execution-latency runner (batch 62). OFFLINE BY DEFAULT.

Without --probe: computes the delay-cost model from cached candles
only, preserves any previously probed RTT block in results.json,
and reports the gate as PENDING if no probe exists yet. With
--probe: measures >=30 live REST RTT samples first (network).

Usage (repo root):
    python3 strategies/execution_latency/run_execution_latency.py
    python3 strategies/execution_latency/run_execution_latency.py --probe
Options: --probe, --samples N (>=30), --results-out.
Measurement only — no orders are ever placed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.execution_latency import latency_core as LC  # noqa: E402
from strategies.execution_latency import risk as RK  # noqa: E402


def _existing_probe(results_path: Path) -> dict | None:
    try:
        with open(results_path, encoding="utf-8") as fh:
            return json.load(fh).get("probe")
    except (OSError, ValueError):
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--probe", action="store_true",
                    help="Opt-in live REST RTT probe (network). Off default.")
    ap.add_argument("--samples", type=int, default=RK.DEFAULT_SAMPLES)
    ap.add_argument("--results-out", default=str(here / "results.json"))
    args = ap.parse_args(argv)
    out = Path(args.results_out)

    if args.probe:
        probe = LC.probe_rtt(n_samples=args.samples)
        print(f"probe {probe['endpoint']} {probe['payload']} "
              f"via {probe['transport']}: n={probe['n_samples']} "
              f"failures={probe['failures']}")
        print(f"RTT ms: median={probe['median_ms']:.1f} "
              f"warm_median={probe['median_warm_ms']:.1f} "
              f"p90={probe['p90_ms']:.1f} p99={probe['p99_ms']:.1f} "
              f"min={probe['min_ms']:.1f} max={probe['max_ms']:.1f} "
              f"cold_first={probe['cold_first_ms']:.1f}")
    else:
        probe = _existing_probe(out)
        print("offline run (no --probe): delay-cost model only"
              + ("; preserving earlier probe block" if probe
                 else "; no probe on record, gate PENDING"))

    result = LC.build_results(probe)
    table = result["delay_cost_model"]
    for coin in RK.COINS:
        c = table["per_coin"][coin]
        costs = " ".join(f"{k}={v:.3f}bp"
                         for k, v in c["delay_cost_bp"].items())
        print(f"  {coin}: bars={c['bars']} median_range="
              f"{c['median_range_bp']:.2f}bp p90_range="
              f"{c['p90_range_bp']:.2f}bp delay_cost {costs}")
    gate = result["gate"]
    print(f"worst coin {table['worst_coin']} 1s delay cost="
          f"{table['worst_1s_cost_bp']:.3f}bp vs haircut budget "
          f"{RK.HAIRCUT_BUDGET_BP:.0f}bp")
    print(f"GATE: {gate['status']} (median_rtt={gate['median_rtt_ms']} "
          f"delay_cost_1s_bp={gate['delay_cost_1s_bp']:.3f}; thresholds "
          f"median<{RK.GATE_MEDIAN_RTT_MS:.0f}ms and "
          f"1s_cost<{RK.GATE_DELAY_COST_BP:.0f}bp)")

    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
