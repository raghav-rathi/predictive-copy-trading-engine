# Winner MFE/MAE — backtest anatomy (batch 64, real cache numbers)

Window [1773525600000, 1797170400000) (2026-03-14 22:00 →
2026-12-13 14:00 UTC excl.); bars BTC 6568 / ETH 6568 / HYPE
6566. Pooled dow+hammer rerun via `strategies.backtest.run_backtest`
with cascade_filter_v2 risk configs, warmups from each
underlying's `risk.WARMUP`, pooled via
`winner_placebo.placebo.combine_results`. Primary cost model:
maker-haircut 9bp RT; taker 11bp RT sensitivity. Diagnostic —
counted print is the winner book once; subsets never add.

## Pooled book (the counted print, once)

| model | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ | Sharpe | maxDD |
|---|---|---|---|---|---|---|---|---|---|
| haircut 9bp | 351 | 43.6 | +13,418.93 | 2,565.33 | **+10,853.60** | 1.63 | +30.92 | 2.82 | −3.4% |
| taker 11bp | 351 | 43.6 | +13,356.58 | 3,119.78 | +10,236.80 | 1.59 | +29.16 | 2.67 | −3.5% |

Per slug (haircut): dow 231 trades, net +$7,252.36, gross
+$8,918.79, fees $1,666.43, PF 1.67, win 44.6%, Sharpe 2.30,
maxDD −5.1%. Hammer 120 trades, net +$3,601.24, gross
+$4,500.14, fees $898.90, PF 1.56, win 41.7%, Sharpe 1.87,
maxDD −3.9%.

## Excursion anatomy (haircut; taker bp stats identical)

| group | n | med MFE bp | med MAE bp | med capture | med give-back $ | med give-back bp | ever +50bp | ever −50bp | med bars |
|---|---|---|---|---|---|---|---|---|---|
| overall | 351 | 178.6 | −99.2 | −0.171 | 155.78 | 192.2 | 83.2% | 74.1% | 15 |
| winners | 153 | 415.0 | −46.4 | 0.523 | 155.78 | 182.2 | 100.0% | 46.4% | 25 |
| losers | 198 | 83.8 | −147.1 | −1.556 | 155.41 | 201.7 | 70.2% | 95.5% | 9 |

- Capture median over 350 trades (1 excluded, MFE $ = 0).
  Capture p25/p75: overall −1.786/+0.451, winners 0.318/0.721,
  losers −3.537/−0.436. Mean capture (−7.52) is meaningless —
  tiny-MFE losers blow the ratio up; median is the statistic.
- MFE bp p25/p75: overall 72.9/373.5, winners 275.4/646.4,
  losers 36.9/144.3. MAE bp p25/p75: overall −169.3/−47.1,
  winners −77.2/−22.7, losers −222.3/−97.7.
- Median MFE $ / MAE $: overall $137.94 / −$77.08, winners
  $272.75 / −$34.84, losers $62.13 / −$114.38.
- Per slug median capture: dow −0.133 (med MFE 191.6bp, med MAE
  −98.9bp, ever+50 85.3%, ever−50 73.6%); hammer −0.375
  (168.4bp, −99.6bp, 79.2%, 75.0%).
- Per coin median capture: BTC −0.279 (MFE 120.3bp, MAE
  −75.6bp), ETH +0.051 (182.9bp, −88.7bp), HYPE −0.257
  (261.0bp, −138.1bp — biggest excursions both ways, worst
  adverse depth).

## Reading

- Winners are excursion-rich and comparatively shallow: median
  winner saw +415bp favourable vs −46bp adverse, held a median
  25 bars, and still gave back a median $155.78 / 182bp from
  peak — exits capture about half the move (median capture
  0.523), consistent with trail/signal exits rather than
  peak-picking. There is headroom in exit timing, but half of
  a 415bp median MFE is already banked.
- Losers were not hopeless at entry: 70.2% were at some point
  +50bp and median loser MFE is 83.8bp, yet they closed at a
  median capture of −1.556 — the book rides losers through
  −147bp median MAE (95.5% ever −50bp) instead of taking the
  early favourable excursion. Whether a +50bp take-profit /
  breakeven-stop overlay helps is a NEW experiment (it would
  also truncate winners); this anatomy only motivates it.
- 1h-bar MFE/MAE is a lower bound on intrabar excursion; tick
  excursions are at least this large and high/low ordering
  inside a bar is unobserved, so "ever +50bp" does not prove a
  +50bp exit was fillable before the adverse leg.

## Verdict

Pre-registered gate **FAIL**: median capture −0.171 < 0.35
(condition 1), median winner MAE −46.4bp > −60bp (condition 2
passes), haircut model; taker identical on both statistics.
Honest caveat: with a 43.6% win rate the all-trades median
capture is negative by construction — the gate as written
tests win-rate-plus-capture, not exit quality alone. Conditional
on winning, capture is a healthy 0.523 and winner MAE is
shallow; the anatomy is more informative than the verdict, and
the gate was not retuned after the fact.
