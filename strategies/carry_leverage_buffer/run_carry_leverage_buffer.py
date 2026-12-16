"""Run the carry leverage-buffer audit (batch 67).

Usage (repo root):
    python3 strategies/carry_leverage_buffer/run_carry_leverage_buffer.py
Paths default repo-relative (resolved from this file), never CWD.
Candles/funding bound to t in [1773525600000, 1797429600000).
Paper only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_leverage_buffer.leverage import (  # noqa: E402
    CANDLE_DIR, FUNDING_DIR, run_audit, summary_lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--out", default=str(here / "results.json"))
    ap.add_argument("--candle-dir", default=str(CANDLE_DIR))
    ap.add_argument("--funding-dir", default=str(FUNDING_DIR))
    args = ap.parse_args(argv)

    res = run_audit(args.candle_dir, args.funding_dir)
    w = res["window"]
    print(f"carry_leverage_buffer window {w['start']} .. "
          f"{w['end_exclusive']} ({w['hours']:.0f}h) long spot / "
          f"short perp, $10k/coin")
    print("gate: at 2x, liquidation distance (49.5%) > 2x worst "
          "observed 7-day adverse move for all 3 coins")
    for line in summary_lines(res):
        print(line)
    g = res["gate"]
    print(f"GATE: dist/worst={g['distance_over_worst_move_by_coin']} "
          f"coinsPassing={g['coins_passing']} verdict={res['verdict']}")
    print("NOTE: liquidation distance is the 1/leverage - 0.5% "
          "approximation; worst observed move is a sample maximum, "
          "not a bound.")
    out = Path(args.out)
    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
