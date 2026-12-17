"""Run the carry breakeven-drag audit (batch 68).

Usage (repo root):
    python3 strategies/carry_breakeven_drag/run_carry_breakeven_drag.py
Paths default repo-relative (resolved from this file), never CWD.
Funding bound to t in [1773525600000, 1797516000000). Paper only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_breakeven_drag.breakeven import (  # noqa: E402
    FUNDING_DIR, run_audit, summary_lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--out", default=str(here / "results.json"))
    ap.add_argument("--funding-dir", default=str(FUNDING_DIR))
    args = ap.parse_args(argv)

    res = run_audit(args.funding_dir)
    w = res["window"]
    print(f"carry_breakeven_drag window {w['start']} .. "
          f"{w['end_exclusive']} ({w['hours']:.0f}h) always-on "
          f"short perp + long spot, $10k/coin")
    print("gate: basket drag-at-4.5%-APR >= 2% AND every coin "
          "zero-breakeven drag > 0%")
    for line in summary_lines(res):
        print(line)
    g = res["gate"]
    print(f"GATE: basketDragAtTarget={g['basket_drag_at_target_pct']:.2f}% "
          f"allCoinsPositive={g['all_coins_positive_breakeven']} "
          f"verdict={res['verdict']}")
    print("NOTE: upper bound — realised spot basis PnL unmodelled; "
          "APR on notional, not total capital.")
    out = Path(args.out)
    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
