# Forward paper v7 — Calibration

## Gate (pre-registered, before running day 7)

This is a **forward ledger, not pass/fail alpha**. The only gate is
**harness integrity**: (1) idempotent rerun — re-running the same
bars changes nothing, adds no fills; (2) watermark monotonic per
book; (3) no lookahead — signal posts at bar close, earliest fill
next bar, strict trade-through only. The verdict is the state of
OOS evidence (n closed trades, cumulative PnL), stated honestly;
no PnL number at this n graduates or kills dow+hammer.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

Result: **PASS** — in-run idempotency probe (deep-copy rerun:
changed=False, 0 bars, 0 fills) plus a CLI rerun leaving the v7
state file byte-identical (md5 `cc75ad8d4db68d94c48216fa54334785`
before and after) and the v6 seed file untouched (md5
`4384e85061cdc2d6c64047520c6b3e12` throughout). results.json
records the day-7 step itself (144 bars, changed=True); it was
restored after the idempotency-check rerun overwrote it with the
no-new-bars summary.

## What v7 is / is not

- Thin continuation: replay engine, strict fill rule and cost
  model are **imported** from `strategies.forward_paper_v2`
  (`runner_v2`, `maker_fill_v2`), not copied. v7 adds state
  seeding (read-only from v6's `forward_week_ledger_v6.json`,
  deep copy, schema/fill-model/cost invariants validated in
  `risk.py`) and the integrity gate.
- Same book: `day_of_week_effect` + `hammer` × BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z, strict trade-through
  ALO (touch ≠ fill), 6-bar fill window, 9bp maker-haircut RT.
- Day-7 slice: bars after v6 watermark 2026-12-13T13:00:00Z
  through 2026-12-14T13:00:00Z (window Dec 12 14:00 → Dec 13
  14:00 UTC, end exclusive) — 24 bars/book, 144 total.
- "Fills added" counts **closed** round trips (house convention).
- Entering day 7 (end of day 6): 3 closed trades, cumulative net
  +$170.51, no open positions. n is tiny; day 7 adds evidence,
  not a verdict.

## Limitations (inherited, unchanged)

- 1h bars: intrabar path unknown; strict trade-through is the
  conservative correction, still an approximation of queue fills.
- No partial fills, no funding payments on open perp positions,
  no liquidation modelling. Paper only; live executor unimplemented.
- Win rate / PF at single-digit n are arithmetic, not evidence
  of edge. Correlated coins mean simultaneous same-direction
  trades are effectively fewer independent observations than n.
- Two consecutive silent days (5 and 6) mean the OOS clock is
  running faster than the trade count; the book's signal rate,
  not just its PnL, is part of what the forward test measures.
