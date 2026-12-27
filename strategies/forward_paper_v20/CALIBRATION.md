# Forward paper v20 — Calibration (batch 78)

## Gate (pre-registered, before running day 20)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only; (4) v19 seed file untouched
(md5 verified before/after). Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v20 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v20 seeds its own
  state read-only from v19's `forward_week_ledger_v19.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-20 slice: bars t in [1798293600000, 1798380000000)
  (2026-12-26T14:00Z -> 2026-12-27T14:00Z, end exclusive),
  after the v19 watermark 2026-12-26T13:00:00Z — 24 bars/book.
  Run label --as-of 2026-12-26 (slice start date).
- Entering day 20: 16 closed trades, cumulative net -$1,180.22
  (PF 0.20), 0 open positions.

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at n~16 are arithmetic, not evidence.

Result: Harness PASS; OOS day 20: 144 bars, 1 close, 0 open;
cumulative 17 trades net -$1,273.43 PF 0.19. v19 seed untouched
(md5 4da1f357fa7e0617d51166a7ca0dc0fb before and after),
idempotent rerun verified (0 bars, 0 fills, state md5 unchanged).
