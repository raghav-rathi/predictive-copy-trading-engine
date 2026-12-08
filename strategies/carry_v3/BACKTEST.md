# Carry v3 — Backtest

Window: t in [1791554400000, 1796738400000) =
2026-10-09 14:00 UTC → 2026-12-08 14:00 UTC (60 days, 1,440 hourly bars).
Custom funding-accrual runner (NOT the directional harness):
$10,000 fixed notional, hourly funding accrual at +rate for the
short perp, blended maker/IOC-fallback costs (open/close $5.40,
switch $10.80). Sign convention: funding_rate > 0 means longs pay
shorts, so the short perp EARNS +rate (verified against
strategies/funding_fade and strategies/backtest.py
funding_pnl_usd). Local cache only:
data/funding/{BTC,ETH,HYPE}_1h.csv + data/candles for the grid.
Funding cache last row 2026-12-08 13:00 UTC.

## Results

| Metric | Value |
|---|---|
| Funding earned (gross) | $59.33 |
| Fees (open/close + switches) | $21.60 |
| Net $ | $37.73 |
| APR on $10,000 | 2.30% |
| Switches | 0 |
| Opens / closes | 2 / 2 |
| Hours invested | 338 / 1,440 (23.5%) |

Fee check: 2 opens × $5.40 + 2 closes × $5.40 = $21.60. ✓
APR check: $37.73 / $10,000 × 8760 / 1440 × 100 = 2.30%. ✓

**GATE: FAIL** — net APR 2.30% vs the 4.5% threshold (ledger
exp. #1). The stricter gate did NOT clear it: v2 failed at
2.05% in its window, v3 fails at 2.30% in this window. The
improvement is +0.25 points on a different window, not a
clearance — and the strict gate's extra selectivity (25 gated
hours vs v2's 74) did not change a single entry: both opens
fired at the same timestamps as v2's, because the first gated
hour of each HYPE funding regime was already a rising hour.

## Per-coin breakdown

| Coin | Hours held | Funding $ | APR (gross, window-annualised) | Switches to | Opens |
|---|---|---|---|---|---|
| BTC | 0 | 0.00 | 0.00% | 0 | 0 |
| ETH | 0 | 0.00 | 0.00% | 0 | 0 |
| HYPE | 338 | 59.33 | 3.61% | 0 | 2 |

All of the funding came from HYPE — the only coin whose
trailing-24h mean funding ever cleared the 0.0025%/hr gate,
and the only one whose current rate ever confirmed it.

## Execution sensitivities (same events, re-priced)

| Cost model | Leg cost | Fees $ | Net $ | APR |
|---|---|---|---|---|
| Blended (80% maker / 20% IOC-taker) | 0.00027 | 21.60 | 37.73 | 2.30% |
| Pure maker (0% fallback) | 0.00020 | 16.00 | 43.33 | 2.64% |
| All taker (100% fallback) | 0.00055 | 44.00 | 15.33 | 0.93% |

No plausible execution model rescues the window: even with
every leg filled as a pure maker (no adverse-selection
fallback at all), APR is 2.64%, still 1.86 points below the
gate. The binding constraint is the regime, not execution —
funding ran at ~0.0006–0.0012%/hr mean, below the gate for
98.3% of hours.

## Gate / 7d-average funding series stats (over window bars, %/hr)

| Coin | Mean 7d avg | Min 7d avg | Max 7d avg | Hours strict-gated | Hours v2-gated (24h mean only) | Hours 7d avg < 0 | Mean hourly rate |
|---|---|---|---|---|---|---|---|
| BTC | 0.0009% | 0.0003% | 0.0012% | 0 (0.0%) | 0 (0.0%) | 0 | 0.0009% |
| ETH | 0.0006% | -0.0001% | 0.0012% | 0 (0.0%) | 0 (0.0%) | 100 | 0.0006% |
| HYPE | 0.0012% | 0.0007% | 0.0028% | 25 (1.7%) | 74 (5.1%) | 0 | 0.0012% |

The strict gate cut HYPE's gated hours by two-thirds (74 → 25)
but changed nothing downstream: the carry still entered at the
first rising gated hour of each regime and held the same two
positions. Selectivity without a participation floor is not a
fix — the gate was already the binding constraint in v2.

## Open/close/switch events

- 2026-10-30 00:00 UTC open: None -> HYPE (first strict-gated hour)
- 2026-11-09 18:00 UTC close: HYPE -> None (24h mean turned
  negative after the 168h minimum hold; held 258h)
- 2026-12-05 05:00 UTC open: None -> HYPE (gate fired again)
- 2026-12-08 13:00 UTC close@window-end: HYPE -> None (held 80h)

## What the numbers say

The stricter gate answered its question: rising-funding
confirmation does not unlock the 4.5% gate in this regime.
Both holds earned $59.33 gross; entry + exit costs took
$21.60 (36% of gross). The second hold was cut short by the
window end after 80h — its funding was still accruing, so the
window boundary, not the strategy, ended it; even annualising
its run-rate forward would not close a 2.2-point gap.

Contrast with the v1 farm (batch 55, 8.7-month window): +$396 at
5.46% APY by staying invested 97.7% of hours on a >0 gate. The
v2/v3 gates trade selectivity for participation and, in a
compressed-funding regime, participation wins: 2.30% APR on
23.5% invested hours vs 5.46% on 97.7%. The gate level was set
a priori (2× baseline) and was NOT tuned to this window — the
FAIL is an honest read of the regime, not a calibration miss to
fix by moving the goalposts.

Note the predicted-funding leg was NOT in this backtest (no
historical series exists). Live paper entries would be stricter
still, so 2.30% is an upper bound on that axis as well. Spot-leg
borrow/custody costs and basis risk are also unmodelled — same
upper-bound caveat as batch 55. The honest conclusion for the
ledger: funding carry in the Oct–Dec 2026 regime pays ~2–2.6%
APR after modelled costs even under the strictest defensible
gate — below the 4.5% bar, and the shortfall is regime, not
gate design. The next lever, if any, is participation (a lower
gate with a hold-time floor) or a different coin universe —
not a stricter version of the same gate.
