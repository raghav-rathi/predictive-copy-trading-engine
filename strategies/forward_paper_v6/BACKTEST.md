# Forward paper v6 — OOS day 6 (batch 64, real cache numbers)

Slice: 2026-12-12T14:00Z → 2026-12-13T13:00Z bars (24/book,
144 total), seeded read-only from v5 state (watermark
2026-12-12T13:00:00Z). Strict trade-through ALO, 9bp haircut RT.
This is forward paper, not a backtest; numbers are realised
paper fills only.

## Day 6 activity

- Closed fills added: **0**. Open positions at slice end: **0**
  (MTM $0.00). No new entries posted (cumulative per-book entry
  stats identical to day 5's) — neither winner signalled a
  fillable entry on any coin during the slice. Second silent
  day in a row.
- Equities unchanged: dow|BTC $10,000.00, dow|ETH $10,105.08,
  dow|HYPE $10,191.15, hammer|BTC $10,000.00, hammer|ETH
  $10,000.00, hammer|HYPE $9,874.28.
- Harness gate: **PASS** (idempotent rerun verified in-run and
  via CLI, state md5 `cc75ad8d4db68d94c48216fa54334785` unchanged
  on rerun, v5 seed untouched; watermarks all advanced to
  2026-12-13T13:00:00Z, t=1797166800000).

## Cumulative OOS since 2026-12-07T14:00:00Z

| | trades | gross $ | fees $ | net $ | win% |
|---|---|---|---|---|---|
| day_of_week_effect | 2 | +301.94 | 5.71 | +296.23 | 100 |
| hammer | 1 | −122.68 | 3.04 | −125.72 | 0 |
| **combined** | **3** | **+179.26** | **8.75** | **+170.51** | **66.7** |

Combined profit factor 2.36 — unchanged from day 5, because day 6
produced no trades at all.

## Verdict

Harness **PASS**; edge verdict: **still none** — n=3 closed
trades (+$170.51) where the 2 wins are one correlated
Thursday-short episode is evidence accumulation, not proof, and
two silent days add clock time but no information. The book stays
live; day 7 continues from `forward_week_ledger_v6.json`.
