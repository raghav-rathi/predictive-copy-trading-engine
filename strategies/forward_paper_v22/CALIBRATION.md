# Forward paper v22 — Calibration (batch 80)

## Gate (pre-registered, before running day 22)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only; (4) v21 seed file untouched
(md5 verified before/after). Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v22 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v22 seeds its own
  state read-only from v21's `forward_week_ledger_v21.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-22 slice: bars t in [1798466400000, 1798552800000)
  (2026-12-28T14:00Z -> 2026-12-29T14:00Z, end exclusive),
  after the v21 watermark 2026-12-28T13:00:00Z — 24 bars/book.
  Run label --as-of 2026-12-28 (slice start date).
- Entering day 22: 20 closed trades, cumulative net -$1,551.43
  (PF 0.16), 0 open positions.

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at n~20 are arithmetic, not evidence.

Result: Harness PASS; OOS day 22: 144 bars, 0 closes, 0 open;
cumulative 20 trades net -$1,551.43 PF 0.16. v21 seed untouched
(md5 05894f6bc02e9b91c1fe2e38ac325675 before and after),
idempotent rerun verified (0 bars, 0 fills, state md5 unchanged).
