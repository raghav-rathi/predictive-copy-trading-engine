# Carry v2 — Backtest

Window: t in [1791381600000, 1796565600000) =
2026-10-07 14:00 UTC → 2026-12-06 14:00 UTC (60 days, 1,440 hourly bars).
Custom funding-accrual runner (NOT the directional harness):
$10,000 fixed notional, hourly funding accrual at +rate for the
short perp, blended maker/IOC-fallback costs (open/close $5.40,
switch $10.80). Sign convention: funding_rate > 0 means longs pay
shorts, so the short perp EARNS +rate (verified against
strategies/funding_fade and strategies/backtest.py
funding_pnl_usd). Local cache only:
data/funding/{BTC,ETH,HYPE}_1h.csv + data/candles for the grid.

## Results

| Metric | Value |
|---|---|
| Funding earned (gross) | $55.25 |
| Fees (open/close + switches) | $21.60 |
| Net $ | $33.65 |
| APR on $10,000 | 2.05% |
| Switches | 0 |
| Opens / closes | 2 / 2 |
| Hours invested | 290 / 1,440 (20.1%) |

Fee check: 2 opens × $5.40 + 2 closes × $5.40 = $21.60. ✓
APR check: $33.65 / $10,000 × 8760 / 1440 × 100 = 2.05%. ✓

**GATE: FAIL** — net APR 2.05% vs the 4.5% threshold (ledger
exp. #1). The carry is net-positive but far below the gate.

## Per-coin breakdown

| Coin | Hours held | Funding $ | Switches to | Opens |
|---|---|---|---|---|
| BTC | 0 | 0.00 | 0 | 0 |
| ETH | 0 | 0.00 | 0 | 0 |
| HYPE | 290 | 55.25 | 0 | 2 |

All of the funding came from HYPE — the only coin whose
trailing-24h mean funding ever cleared the 0.0025%/hr gate.

## Gate / 7d-average funding series stats (over window bars, %/hr)

| Coin | Mean 7d avg | Min 7d avg | Max 7d avg | Hours gated | Hours 7d avg < 0 | Mean hourly rate |
|---|---|---|---|---|---|---|
| BTC | 0.0009% | 0.0003% | 0.0012% | 0 (0.0%) | 0 | 0.0009% |
| ETH | 0.0006% | -0.0001% | 0.0012% | 0 (0.0%) | 100 | 0.0006% |
| HYPE | 0.0012% | 0.0007% | 0.0028% | 74 (5.1%) | 0 | 0.0012% |

## Open/close/switch events

- 2026-10-30 00:00 UTC open: None -> HYPE (first gated hour)
- 2026-11-09 18:00 UTC close: HYPE -> None (24h mean turned
  negative after the 168h minimum hold; held 258h)
- 2026-12-05 05:00 UTC open: None -> HYPE (gate fired again)
- 2026-12-06 13:00 UTC close@window-end: HYPE -> None (held 32h)

## What the numbers say

The gate did its job and the job was to stay out: funding in
this window ran at ~0.0006–0.0012%/hr mean, below the 0.0025%/hr
gate and roughly at or below the 0.00125%/hr structural baseline
for 95% of hours. The two HYPE holds earned $55.25 gross; entry
+ exit costs took $21.60 (39% of gross). The second hold was cut
short by the window end after only 32h — its funding was still
accruing, so the window boundary, not the strategy, ended it.

Contrast with the v1 farm (batch 55, 8.7-month window): +$396 at
5.46% APY by staying invested 97.7% of hours on a >0 gate. The
v2 gate trades selectivity for participation and, in a
compressed-funding regime, participation wins: 2.05% APR on
20.1% invested hours vs 5.46% on 97.7%. The gate level was set
a priori (2× baseline) and was NOT tuned to this window — the
FAIL is an honest read of the regime, not a calibration miss to
fix by moving the goalposts.

Note the predicted-funding leg was NOT in this backtest (no
historical series exists). Live paper entries would be stricter
still, so 2.05% is an upper bound on that axis as well. Spot-leg
borrow/custody costs and basis risk are also unmodelled — same
upper-bound caveat as batch 55.
