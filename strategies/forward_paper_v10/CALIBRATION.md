# Forward paper v10 — Calibration

## Gate (pre-registered, before running day 10)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only. Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v10 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v10 seeds its own
  state read-only from v9's `forward_week_ledger_v9.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-10 slice: bars t in [1797429600000, 1797516000000)
  (2026-12-16T14:00Z -> 2026-12-17T14:00Z, end exclusive),
  after the v9 watermark 2026-12-16T13:00:00Z — 24 bars/book.
- Entering day 10: 6 closed trades, cumulative net -$29.05,
  no open positions.

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at single-digit n are arithmetic, not evidence.

Result: **harness PASS** — day 10 closed 3 dow trades (one per
coin, all losers in aggregate -$334.06 for the day), cumulative
OOS 9 trades / -$363.11 / PF 0.45, 0 open. v9 seed untouched
(md5 `db3331433972a8fe18e9b02526400c47` before and after).
Idempotent rerun verified (0 bars, 0 fills on second pass;
results.json restored from the first-pass run).
