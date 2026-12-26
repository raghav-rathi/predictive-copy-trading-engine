# carry_funding_gap_audit — backtest (batch 77)

Window t in [1773525600000, 1798293600000)
(2026-03-14T22:00Z to 2026-12-26T14:00Z exclusive);
6,880 expected hourly slots per coin. Raw cache rows
audited as stored — no dedup/sort cleaning. Data-integrity
diagnostic only; no trades, no PnL (same carry book as
prior units, nothing double-counted).

Structural integrity is perfect on all three coins:
BTC/ETH/HYPE each have exactly 6,880 rows, 0 missing
hours, 0 duplicate timestamps, 0 non-hour-aligned rows,
0 zero-rate hours, 0 extreme hours (|rate| > 0.1%/hr).
Rate ranges: BTC -4.378e-05..8.977e-05,
ETH -7.671e-05..8.344e-05, HYPE -9.690e-05..2.174e-04.

The stale clause fails decisively. Identical consecutive
rate values are everywhere: 3,017 repeat pairs on BTC,
3,087 on ETH, 4,469 on HYPE (of 6,879 adjacent pairs).
Longest identical runs, all at exactly 1.25e-05/hr:
ETH 336h (2026-09-23T09:00Z to 2026-10-07T09:00Z),
BTC 269h (2026-07-03T09:00Z to 2026-07-14T14:00Z),
HYPE 100h (2026-03-20T10:00Z to 2026-03-24T14:00Z).

Verdict: **FAIL** the pre-registered gate (missing +
duplicates = 0 passes, but max stale run 336h >> 12h).
Honest read: this is almost certainly NOT a frozen feed.
1.25e-05/hr is Hyperliquid's default funding rate (the
0.01%/8h interest component); when the premium component
is clamped/near zero, funding pins at exactly the default
for days to weeks. The cache is structurally complete —
every carry result's hour count is trustworthy — but
"stale" here measures default-rate pinning, a real market
feature that carry accounting should treat as genuine
income, not missing data. What it does warn against:
treating 6,880 hourly prints as 6,880 independent
observations; long pinned stretches mean effective sample
sizes in every carry diagnostic are far smaller.
