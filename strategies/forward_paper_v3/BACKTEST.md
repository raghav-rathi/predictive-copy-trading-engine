# Forward paper v3 — OOS day 3 (batch 61, real cache numbers)

Slice: 2026-12-09T14:00Z → 2026-12-10T13:00Z bars (24/book,
144 total), seeded read-only from v2 state (watermark
2026-12-09T13:00:00Z). Strict trade-through ALO, 9bp haircut RT.

## Day 3 activity

- Closed fills added: **0**. Entries filled/opened: **2**.
- `day_of_week_effect` ETH **short** @ $1,509.50, qty 2.3371,
  entry 2026-12-10T00:00Z, stop $1,513.58. Last close $1,470.00
  → MTM **+$92.32** (pre-exit-fees, not in equity).
- `day_of_week_effect` HYPE **short** @ $64.388, qty 46.0165,
  entry 2026-12-10T00:00Z, stop $65.30. Last close $63.518
  → MTM **+$40.03**.
- `day_of_week_effect` BTC: 1 entry posted, **cancelled** unfilled
  after the 6-bar window (no strict trade-through) — the strict
  fill rule doing its job.
- `hammer` × BTC/ETH/HYPE: no signals filled, no positions.
- Open positions at slice end: **2** (above). No pending orders.
- Harness gate: **PASS** (idempotent rerun verified in-run and
  via CLI; watermarks all advanced to 2026-12-10T13:00:00Z).

## Cumulative OOS since 2026-12-07T14:00:00Z

| | trades | gross $ | fees $ | net $ | win% |
|---|---|---|---|---|---|
| day_of_week_effect | 0 | 0.00 | 0.00 | 0.00 | — |
| hammer | 1 | −122.68 | 3.04 | −125.72 | 0 |
| **combined** | **1** | **−122.68** | **3.04** | **−125.72** | **0** |

Book equities (realised): five books $10,000.00, hammer|HYPE
$9,874.28. Unrealised MTM on the 2 open dow shorts: +$132.35
combined, before exit costs — if both stopped out at their stops
the day-3 entries would instead realise roughly −$9.54 (ETH) /
−$42.20 (HYPE) gross. Thursday shorts are dow's historical profit
engine (~75% of in-sample profit); these two are that trade, live
in paper, unresolved.

## Verdict

Harness **PASS**; edge verdict: **none yet** — n=1 closed trade
(−$125.72) plus 2 open positions is evidence accumulation. The
book stays live; day 4 continues from `forward_week_ledger_v3.json`.
