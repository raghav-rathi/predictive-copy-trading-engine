# Forward paper v14 — Calibration (batch 72)

## Gate (pre-registered, before running day 14)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only; (4) v13 seed file untouched
(md5 verified before/after). Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v14 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v14 seeds its own
  state read-only from v13's `forward_week_ledger_v13.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-14 slice: bars t in [1797775200000, 1797861600000)
  (2026-12-20T14:00Z -> 2026-12-21T14:00Z, end exclusive),
  after the v13 watermark 2026-12-20T13:00:00Z — 24 bars/book.
- Entering day 14: 10 closed trades, cumulative net -$425.61
  (PF 0.41), 0 open positions.

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at n~10 are arithmetic, not evidence.

Result: Harness PASS; OOS day 14: 144 bars, 3 closes, 0 open;
cumulative 13 trades net -$765.78 PF 0.28. v13 seed untouched
(md5 f55c7fb07a3fc9d56c82edbad525805e), idempotent rerun verified.
