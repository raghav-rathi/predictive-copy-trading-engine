# Backtest — carry_deployment (batch 62)

Window t in [1773525600000, 1796997600000), 2026-03-14T22:00Z →
2026-12-11T14:00Z excl., 6,520h. Funding cache covers the window
fully (6,520 contiguous hours per coin). Always-on short perp +
long spot, $10k notional per coin; basket = $10k total
equal-weight (mean funding rate). Cost model: maker both legs,
11bp round trip once (spot 4.0bp + perp 1.5bp per side) = $11
per $10k, amortised drag 0.148% APR. Spot-leg drag scenarios
0%/2%/5% APR. **Upper bound**: realised spot basis PnL, maker
non-fill, ADL, downtime unmodelled.

## Headline (per $10k)

| Book | Gross $ | Gross APR | Net APR drag 0% | Net APR drag 2% | Net APR drag 5% | Net $ @2% |
|---|---|---|---|---|---|---|
| BTC | 456.33 | 6.13% | 5.98% | 3.98% | 0.98% | 296.48 |
| ETH | 454.17 | 6.10% | 5.95% | 3.95% | 0.95% | 294.31 |
| HYPE | 726.00 | 9.75% | 9.61% | 7.61% | 4.61% | 566.14 |
| **Basket** | **545.50** | **7.33%** | **7.18%** | **5.18%** | **2.18%** | **385.64** |

HYPE carries the basket: BTC/ETH alone fail the 4.5% bar at 2%
drag (3.98%/3.95%); HYPE clears even at 5% drag (4.61%).

## Hourly accrual at 2% drag

| Book | Expectancy $/day | Positive hours | Max DD $ (% notional) |
|---|---|---|---|
| BTC | 1.13 | 75.9% | -30.72 (-0.31%) |
| ETH | 1.12 | 77.7% | -31.41 (-0.31%) |
| HYPE | 2.12 | 88.2% | -4.67 (-0.05%) |
| Basket | 1.46 | 85.0% | -14.12 (-0.14%) |

Positive-funding hour share (gross): BTC 81.9%, ETH 82.3%,
HYPE 90.2%, basket (mean rate > 0) 90.7%. Hourly-accrual Sharpe
is 49–83 — an artefact of tiny hourly funding variance with
basis/price risk excluded; it is NOT a risk measure for this
book and is reported in results.json only for completeness.

## Negative-funding episodes

| Book | Longest r<0 streak | Cum. funding in streak | Worst 7d funding | Worst 30d funding | Worst 30d net @2% drag |
|---|---|---|---|---|---|
| BTC | 45h (1.9d) from 2026-04-01T11Z | -0.047% | -$13.19 (-0.132%, -6.88% APR) from 2026-03-30 | -$8.50 (-0.085%) | -$24.93 (-0.249%) |
| ETH | 64h (2.7d) from 2026-04-17T08Z | -0.111% | -$23.63 (-0.236%, -12.32% APR) from 2026-04-14 | -$4.52 (-0.045%) | -$20.96 (-0.210%) |
| HYPE | 13h (0.5d) from 2026-04-19T04Z | -0.013% | +$1.00 (+0.010%) | +$41.41 (+0.414%) | +$24.97 (+0.250%) |
| Basket | 29h (1.2d) from 2026-04-18T15Z | -0.033% | -$9.99 (-0.100%, -5.21% APR) from 2026-04-14 | +$10.14 (+0.101%) | -$6.30 (-0.063%) |

All the pain is front-loaded (late Mar–Apr 2026); no coin had a
negative rolling-30d funding sum worse than -0.085% of notional
in this window. That is a benign regime sample, not a bound.

## Basis stress (per $10k, one-off shock)

Perp richens vs spot: -2% basis = **-$200**, -5% = **-$500**
(reverse signs if perp cheapens). Years of net carry @2% drag
to recover: basket 0.39y (2%) / 0.97y (5%); BTC 0.50y / 1.26y;
ETH 0.51y / 1.26y; HYPE 0.26y / 0.66y. One 5% dislocation
erases ~a year of basket carry — basis, not funding sign, is
the deployment risk.

## Leverage / total capital (basket, net @2% drag)

| Perp leverage | Perp margin | Total capital (spot+margin) | Adverse move exhausting margin* | Net APR on total capital |
|---|---|---|---|---|
| 1x | $10,000 | $20,000 | 100% | 2.59% |
| 2x | $5,000 | $15,000 | 50% | 3.45% |

*Isolated margin, maintenance margin ignored (upper-bound
buffer); spot-leg gains do not offset perp margin unless
cross-margined in one account. Per-coin APR on total capital
@2% drag: BTC 1.99%/2.66%, ETH 1.98%/2.64%, HYPE 3.80%/5.07%
(1x/2x). The headline 5.18% is on notional, not on capital
actually tied up.

## Gate

Pre-registered (CALIBRATION.md): basket net APR after 2% drag
> 4.5% AND worst 30d net funding > -1% of capital.
**PASS**: 5.18% > 4.5% and -0.063% > -1%.

Honest reading: always-on carry survives honest entry/exit
costs and a 2% spot drag in this window, but (a) it is
HYPE-dependent, (b) at 5% spot drag the basket is 2.18% on
notional / ~1.1–1.5% on total capital — below any sensible
hurdle, (c) a single 2–5% basis dislocation costs 0.4–1.0
years of carry, and (d) the window contained no prolonged
negative-funding regime. Deployment case rests on keeping
spot drag ≤2%, basis controlled (same-venue spot/perp,
cross-margin), and accepting HYPE concentration — not on the
headline APR.
