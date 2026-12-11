# Forward paper v4 — Calibration

## Gate (pre-registered, first)

This is a **forward ledger, not pass/fail alpha**. The only gate is
**harness integrity**: (1) idempotent rerun — re-running the same
bars changes nothing, adds no fills; (2) watermark monotonic per
book; (3) no lookahead — signal posts at bar close, earliest fill
next bar, strict trade-through only. The verdict is the state of
OOS evidence (n closed trades, cumulative PnL), stated honestly;
no PnL number at this n graduates or kills dow+hammer.

Result: **PASS** — in-run idempotency probe (deep-copy rerun:
changed=False, 0 bars, 0 fills) plus a CLI rerun leaving the v4
state file byte-identical (md5 `033538a72005d3a62a7d7db54f34e441`
before and after) and the v3 seed file untouched (md5
`c8a1b87c20329bcc400fcc74390414f3` throughout).

## What v4 is / is not

- Thin continuation: replay engine, strict fill rule and cost
  model are **imported** from `strategies.forward_paper_v2`
  (`runner_v2`, `maker_fill_v2`), not copied. v4 adds state
  seeding (read-only from v3's `forward_week_ledger_v3.json`,
  deep copy, schema/fill-model/cost invariants validated in
  `risk.py`) and the integrity gate.
- Same book: `day_of_week_effect` + `hammer` × BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z, strict trade-through
  ALO (touch ≠ fill), 6-bar fill window, 9bp maker-haircut RT
  (1.5bp maker + 3bp adverse-selection haircut per side).
- Day-4 slice: bars after v3 watermark 2026-12-10T13:00:00Z
  through 2026-12-11T13:00:00Z (window Dec 10 14:00 → Dec 11
  14:00 UTC, end exclusive) — 24 bars/book, 144 total.
- "Fills added" counts **closed** round trips (house convention).

## Limitations (inherited, unchanged)

- 1h bars: intrabar path unknown; strict trade-through is the
  conservative correction, still an approximation of queue fills.
- No partial fills, no funding payments on open perp positions,
  no liquidation modelling. Paper only; live executor unimplemented.
- n=3 closed trades: win rate / PF are arithmetic, not evidence
  of edge. Both dow wins are the same Thursday-short episode on
  correlated coins — effectively one observation, not two.
