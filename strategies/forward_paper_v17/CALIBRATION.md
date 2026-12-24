# Forward paper v16 — Calibration (batch 75)

## Gate (pre-registered, before running day 17)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only; (4) v16 seed file untouched
(md5 verified before/after). Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v16 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v16 seeds its own
  state read-only from v16's `forward_week_ledger_v16.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-17 slice: bars t in [1798034400000, 1798120800000)
  (2026-12-24T14:00Z -> 2026-12-24T14:00Z, end exclusive),
  after the v16 watermark 2026-12-23T13:00:00Z — 24 bars/book.
- Entering day 17: 13 closed trades, cumulative net -$765.78
  (PF 0.28), 0 open positions.

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at n~13 are arithmetic, not evidence.


Result: Harness PASS; OOS day 17: 144 bars, 2 closes, 1 open;
cumulative 15 trades net -$1,077.55 PF 0.22. v16 seed untouched
(md5 d6cf7ffa00e27a1835ced652e4a3d8c8), idempotent rerun verified.
