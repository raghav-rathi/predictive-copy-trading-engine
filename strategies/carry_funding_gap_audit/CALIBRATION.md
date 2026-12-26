# carry_funding_gap_audit — Calibration (batch 77)

## Question
Every carry result in the ledger (batches 62-76) rests on the
local funding cache `data/funding/{BTC,ETH,HYPE}_1h.csv`.
Is that cache complete and clean over the batch window —
no missing hours, no duplicate or misaligned timestamps, no
long stale stretches where the rate repeats identically
(suggesting a frozen feed rather than a market print)?

## Gate (pre-registered, before running)
PASS iff total missing hours + total duplicate timestamps
across BTC/ETH/HYPE = 0 AND no stale run (identical
consecutive hourly rate values) longer than 12h on any coin.
PASS means the cache can be trusted as-is for carry
accounting. FAIL means named coins/periods need repair or
exclusion before their carry numbers are relied on.
Thresholds fixed before any batch-77 run; not tuned after.

## Method
Raw rows (no dedup, no sorting tricks) with t in
[1773525600000, 1798293600000) (2026-03-14T22:00Z to
2026-12-26T14:00Z exclusive; 6,880 expected hourly slots).
Per coin: expected slots, rows present, missing hours
(count, contiguous periods, longest gap), duplicate
timestamps, non-hour-aligned timestamps, zero-rate hours
and longest zero run, stale repeats (adjacent identical
values; longest run), min/max rate, count of extremes
|rate| > 0.1%/hr. Runs computed on the deduplicated,
time-sorted series and broken by any time gap > 1h.
Basket summary aggregates the three coins. Data-integrity
diagnostic only; no trades, no PnL.

## Limitations
Identical consecutive rates are not proof of a frozen feed:
Hyperliquid funding can genuinely pin at a default/clamped
value for stretches. The audit flags duration, not cause.
It also cannot detect wrong-but-plausible values, only
structural defects. Window is the batch window; defects
outside it are out of scope.

Result: FAIL — 0 missing + 0 duplicates, but max stale run 336h (ETH, at the 1.25e-05 default rate) vs <= 12h. See BACKTEST.md (gate above
was fixed first).
