# Forward paper v4 — OOS day 4 (batch 62, real cache numbers)

Slice: 2026-12-10T14:00Z → 2026-12-11T13:00Z bars (24/book,
144 total), seeded read-only from v3 state (watermark
2026-12-10T13:00:00Z). Strict trade-through ALO, 9bp haircut RT.
This is forward paper, not a backtest; numbers are realised
paper fills only.

## Day 4 activity

- Closed fills added: **2**. Open positions at slice end: **0**
  (MTM $0.00). No pending orders reported.
- `day_of_week_effect` ETH **short** @ $1,509.50 (2026-12-10T00:00Z,
  qty 2.3371) exited on **signal** @ $1,463.20,
  2026-12-11T01:00:00Z, held 25 bars: gross +$108.21,
  fees $3.13, **net +$105.08**. Book equity $10,105.08.
- `day_of_week_effect` HYPE **short** @ $64.388 (2026-12-10T00:00Z,
  qty 46.0165) exited on **signal** @ $60.178,
  2026-12-11T01:00:00Z, held 25 bars: gross +$193.73,
  fees $2.58, **net +$191.15**. Book equity $10,191.15.
- `day_of_week_effect` BTC, `hammer` × BTC/ETH/HYPE: no fills,
  no positions. Equities $10,000.00 / $10,000.00 / $10,000.00 /
  $9,874.28 (hammer|HYPE, unchanged).
- Harness gate: **PASS** (idempotent rerun verified in-run and
  via CLI, state md5 unchanged; watermarks all advanced to
  2026-12-11T13:00:00Z, t=1796994000000).

## Cumulative OOS since 2026-12-07T14:00:00Z

| | trades | gross $ | fees $ | net $ | win% |
|---|---|---|---|---|---|
| day_of_week_effect | 2 | +301.94 | 5.71 | +296.23 | 100 |
| hammer | 1 | −122.68 | 3.04 | −125.72 | 0 |
| **combined** | **3** | **+179.26** | **8.75** | **+170.51** | **66.7** |

Combined profit factor 2.36. The day-3 Thursday shorts — dow's
historical profit engine (~75% of in-sample profit) — resolved
profitably and flipped the cumulative ledger net-positive for
the first time.

## Verdict

Harness **PASS**; edge verdict: **still none** — n=3 closed
trades (+$170.51) where the 2 wins are one correlated
Thursday-short episode is evidence accumulation, not proof.
The book stays live; day 5 continues from
`forward_week_ledger_v4.json`.
