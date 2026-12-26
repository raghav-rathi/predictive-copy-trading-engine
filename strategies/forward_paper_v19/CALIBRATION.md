# Forward paper v19 — Calibration (batch 77)

## Gate (pre-registered, before running day 19)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only; (4) v18 seed file untouched
(md5 verified before/after). Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v19 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v19 seeds its own
  state read-only from v18's `forward_week_ledger_v19.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-18 slice: bars t in [1798207200000, 1798293600000)
  (2026-12-25T14:00Z -> 2026-12-26T14:00Z, end exclusive),
  after the v18 watermark 2026-12-25T13:00:00Z — 24 bars/book.
  Run label --as-of 2026-12-25 (slice start date).
- Entering day 19: 15 closed trades, cumulative net -$1,077.55
  (PF 0.22), 1 open position (dow HYPE short, MTM -$49.28).

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at n~15 are arithmetic, not evidence.

Result: Harness PASS; OOS day 19: 144 bars, 1 close, 0 open;
cumulative 16 trades net -$1,180.22 PF 0.20. v18 seed untouched
(md5 56b4e75d65adbf60515d1792a9cbf5a0 before and after),
idempotent rerun verified (0 bars, 0 fills, state md5 unchanged).
