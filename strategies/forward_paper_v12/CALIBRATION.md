# Forward paper v12 — Calibration

## Gate (pre-registered, before running day 12)
Forward ledger, not pass/fail alpha. Only gate is **harness
integrity**: (1) idempotent rerun; (2) watermark monotonic per
book; (3) no lookahead — signal at bar close, earliest fill next
bar, strict trade-through only. Verdict is the state of OOS
evidence (n, cumulative PnL), stated honestly.

Cost model: maker-with-adverse-selection-haircut, 9bp round trip
(1.5bp maker fee + 3bp haircut per side), strict trade-through
ALO fills, 6-bar fill window.

## What v12 is / is not
- Thin continuation: replay engine imported from
  `strategies.forward_paper_v2`, not copied. v12 seeds its own
  state read-only from v11's `forward_week_ledger_v11.json`.
- Same book: `day_of_week_effect` + `hammer` x BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z.
- Day-12 slice: bars t in [1797602400000, 1797688800000)
  (2026-12-18T14:00Z -> 2026-12-19T14:00Z, end exclusive),
  after the v11 watermark 2026-12-18T13:00:00Z — 24 bars/book.
- Entering day 12: 9 closed trades, cumulative net -$363.11
  (PF 0.45), 1 open position (hammer HYPE short, entry $63.97,
  MTM +$29.30 at the v11 close).

## Limitations (inherited, unchanged)
1h bars, no partial fills, no funding on open positions, no
liquidation modelling. Paper only; live executor unimplemented.
Win rate / PF at n=10 are arithmetic, not evidence.

Result: Harness PASS; OOS day 12: 144 bars, 1 close (hammer HYPE
short stopped out, net -$62.50 — trade #10), 0 open; cumulative
10 trades net -$425.61 PF 0.41. v11 seed untouched (md5
verified), idempotent rerun verified.
