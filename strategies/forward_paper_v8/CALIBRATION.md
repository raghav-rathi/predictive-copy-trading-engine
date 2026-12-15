# Forward paper v8 — Calibration

## Gate (pre-registered, before running day 8)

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

## What v8 is / is not

- Thin continuation: replay engine, strict fill rule and cost
  model are **imported** from `strategies.forward_paper_v2`
  (`runner_v2`, `maker_fill_v2`), not copied. v8 adds state
  seeding (read-only from v7's `forward_week_ledger_v7.json`,
  deep copy, schema/fill-model/cost invariants validated in
  `risk.py`) and the integrity gate.
- Same book: `day_of_week_effect` + `hammer` × BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z, strict trade-through
  ALO (touch ≠ fill), 6-bar fill window, 9bp maker-haircut RT.
- Day-8 slice: bars t in [1797256800000, 1797343200000)
  (2026-12-14T14:00Z → 2026-12-15T14:00Z, end exclusive),
  after the v7 watermark 2026-12-14T13:00:00Z — 24 bars/book,
  144 total.
- "Fills added" counts **closed** round trips (house convention).
- Entering day 8 (end of day 7): 6 closed trades, cumulative net
  -$29.05, no open positions. n is tiny; day 8 adds evidence,
  not a verdict.

## Limitations (inherited, unchanged)

- 1h bars: intrabar path unknown; strict trade-through is the
  conservative correction, still an approximation of queue fills.
- No partial fills, no funding payments on open perp positions,
  no liquidation modelling. Paper only; live executor unimplemented.
- Win rate / PF at single-digit n are arithmetic, not evidence
  of edge. Correlated coins mean simultaneous same-direction
  trades are effectively fewer independent observations than n.

Result: **PASS** — day 8 silent (144 bars, 0 fills added, 0 open),
cumulative unchanged at 6 trades / -$29.05 / PF 0.91. In-run
idempotency probe plus a CLI rerun leaving the v8 state file
byte-identical (md5 `1df94aab98d6eb41492c118b441c8957` before and
after) and the v7 seed file untouched (md5
`3708a34765256c4b3a1e30900624f8eb` throughout). results.json
records the day-8 step itself (144 bars, changed=True); it was
restored after the idempotency-check rerun overwrote it with the
no-new-bars summary.
