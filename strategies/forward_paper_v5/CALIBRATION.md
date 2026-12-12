# Forward paper v5 — Calibration

## Gate (pre-registered, before running day 5)

This is a **forward ledger, not pass/fail alpha**. The only gate is
**harness integrity**: (1) idempotent rerun — re-running the same
bars changes nothing, adds no fills; (2) watermark monotonic per
book; (3) no lookahead — signal posts at bar close, earliest fill
next bar, strict trade-through only. The verdict is the state of
OOS evidence (n closed trades, cumulative PnL), stated honestly;
no PnL number at this n graduates or kills dow+hammer.

Result: **PASS** — in-run idempotency probe (deep-copy rerun:
changed=False, 0 bars, 0 fills) plus a CLI rerun leaving the v5
state file byte-identical (md5 `578f78246695787d840964c11978aa28`
before and after that check) and the v4 seed file untouched (md5
`033538a72005d3a62a7d7db54f34e441` throughout). Note: results.json
was then regenerated from a fresh seed so it records the day-5
step itself (144 bars, changed=True); the shipped v5 state md5 is
`4384e85061cdc2d6c64047520c6b3e12` (state carries a run timestamp,
so a re-seed is not byte-identical — reruns on the shipped state
are).

## What v5 is / is not

- Thin continuation: replay engine, strict fill rule and cost
  model are **imported** from `strategies.forward_paper_v2`
  (`runner_v2`, `maker_fill_v2`), not copied. v5 adds state
  seeding (read-only from v4's `forward_week_ledger_v4.json`,
  deep copy, schema/fill-model/cost invariants validated in
  `risk.py`) and the integrity gate.
- Same book: `day_of_week_effect` + `hammer` × BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z, strict trade-through
  ALO (touch ≠ fill), 6-bar fill window, 9bp maker-haircut RT
  (1.5bp maker + 3bp adverse-selection haircut per side).
- Day-5 slice: bars after v4 watermark 2026-12-11T13:00:00Z
  through 2026-12-12T13:00:00Z (window Dec 11 14:00 → Dec 12
  14:00 UTC, end exclusive) — 24 bars/book, 144 total.
- "Fills added" counts **closed** round trips (house convention).
- Entering day 5 (end of day 4): 3 closed trades, cumulative net
  +$170.51, no open positions. n is tiny; day 5 adds evidence,
  not a verdict.

## Limitations (inherited, unchanged)

- 1h bars: intrabar path unknown; strict trade-through is the
  conservative correction, still an approximation of queue fills.
- No partial fills, no funding payments on open perp positions,
  no liquidation modelling. Paper only; live executor unimplemented.
- Win rate / PF at single-digit n are arithmetic, not evidence
  of edge. Correlated coins mean simultaneous same-direction
  trades are effectively fewer independent observations than n.
