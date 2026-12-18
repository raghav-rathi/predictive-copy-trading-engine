# Forward paper v11 — Calibration

## Gate (pre-registered, before running day 11)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only. Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v11 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v11 seeds its own
  state read-only from v10's `forward_week_ledger_v10.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-11 slice: bars t in [1797516000000, 1797602400000)
  (2026-12-17T14:00Z -> 2026-12-18T14:00Z, end exclusive),
  after the v10 watermark 2026-12-17T13:00:00Z — 24 bars/book.
- Entering day 11: 9 closed trades, cumulative net -$363.11
  (PF 0.45), no open positions.

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at single-digit n are arithmetic, not evidence.

Result: Harness PASS; OOS day 11: 144 bars, 0 closes, 1 open (hammer HYPE short, MTM +$29.30); cumulative unchanged 9 trades net -$363.11 PF 0.45. v10 seed untouched (md5 verified), idempotent rerun verified.
