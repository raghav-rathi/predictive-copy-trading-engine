"""Runner for carry_funding_persistence (batch 65).

Paper only, local funding CSVs. Window [1773525600000,
1797256800000). Gate pre-registered in CALIBRATION.md.

Usage (from repo root):
    python3 strategies/carry_funding_persistence/run_carry_funding_persistence.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.carry_funding_persistence import persistence as core
from strategies.carry_funding_persistence import risk as cfg


def main() -> None:
    analysis = core.analyze()
    for line in core.summary_lines(analysis):
        print(line)
    verdict = "PASS" if analysis["gate"]["passes"] else "FAIL"
    print(f"GATE: verdict={verdict} gate={analysis['gate']}")
    out = {"window": {"start_ms": cfg.WINDOW_START_MS,
                      "end_ms": cfg.WINDOW_END_MS},
           "cost_note": "Upper bound: funding only, no spot drag/fees; "
                        "gate is gross conditional APR vs ledger 4.5% net gate.",
           "analysis": analysis, "gate": analysis["gate"],
           "verdict": verdict}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
