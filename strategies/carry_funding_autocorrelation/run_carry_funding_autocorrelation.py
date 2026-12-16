"""Run the carry funding-autocorrelation audit (batch 67).

Usage (repo root):
    python3 strategies/carry_funding_autocorrelation/run_carry_funding_autocorrelation.py
Paths default repo-relative (resolved from this file), never CWD.
Funding bound to t in [1773525600000, 1797429600000). Paper only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_funding_autocorrelation.autocorrelation import (  # noqa: E402
    FUNDING_DIR, run_audit, summary_lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--out", default=str(here / "results.json"))
    ap.add_argument("--funding-dir", default=str(FUNDING_DIR))
    args = ap.parse_args(argv)

    res = run_audit(args.funding_dir)
    w = res["window"]
    print(f"carry_funding_autocorrelation window {w['start']} .. "
          f"{w['end_exclusive']} ({w['hours']:.0f}h) hourly funding")
    print("gate: lag-24 autocorrelation > 0.3 for >=2/3 coins AND "
          "24h sign persistence > 0.6 for >=2/3 coins")
    for line in summary_lines(res):
        print(line)
    g = res["gate"]
    print(f"GATE: autocorr24={g['autocorrelation_by_coin']} "
          f"passing={g['coins_passing_autocorrelation']} "
          f"signPersist24={g['sign_persistence_by_coin']} "
          f"passing={g['coins_passing_sign_persistence']} "
          f"verdict={res['verdict']}")
    print("NOTE: persistence measurement only -- no trades, no PnL; "
          "mean APR is gross on notional.")
    out = Path(args.out)
    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
