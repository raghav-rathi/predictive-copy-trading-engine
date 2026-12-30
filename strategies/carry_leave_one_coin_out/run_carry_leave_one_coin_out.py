"""Runner for carry_leave_one_coin_out (batch 81). Paper only, no network.
Usage (repo root): python3 strategies/carry_leave_one_coin_out/run_carry_leave_one_coin_out.py"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from strategies.carry_leave_one_coin_out import leave_one_out as core
from strategies.carry_leave_one_coin_out import risk as R
from strategies.carry_leave_one_coin_out.funding_loader import load_aligned

def main() -> None:
    t, rates = load_aligned(R.COINS)
    a = core.analyze(t, rates)
    for line in core.summary_lines(a):
        print(line)
    print(f"GATE: {'PASS' if a['gate']['passes'] else 'FAIL'} gate={a['gate']}")
    out = {"window": {"start_ms": R.START_MS, "end_ms": R.END_MS},
           "cost_models": R.COST_BP, "analysis": a,
           "verdict": "PASS" if a["gate"]["passes"] else "FAIL"}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")

if __name__ == "__main__":
    main()
