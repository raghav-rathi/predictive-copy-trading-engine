# Maker fill simulation — backtest (batch 64, real cache numbers)

Window [1773525600000, 1797170400000): 2026-03-14 22:00 →
2026-12-13 14:00 UTC excl. (BTC/ETH 6,568 bars, HYPE 6,566).
Primary cost model **maker-haircut 9bp RT** (0.015% maker fee/side
+ 0.03% adverse-selection haircut/side); taker 11bp RT sensitivity.
Baseline pooled book: 351 trades, win 43.6%, gross +$13,418.93,
fees $2,565.33, net **+$10,853.60**, PF 1.63, expectancy $30.92,
Sharpe 2.82, maxDD −3.4% (dow 231 trades net +$7,252.36 PF 1.67;
hammer 120 trades net +$3,601.24 PF 1.56) — same trade set as
batch 63; the extra day added no closed trades.

Fill model (pre-registered): post-only limit at the signal-bar
close, resting K=4 bars from the entry bar, fill only on strict
trade-through (long low < limit, short high > limit; touch does
not fill). Filled trades keep baseline exit/quantity/fees, gross
adjusted for limit-vs-entry price difference.

## Filled vs missed (haircut; partition of the 351 baseline trades)

| book | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| baseline | 351 | 43.6 | +13,418.93 | 2,565.33 | +10,853.60 | 1.63 | +30.92 |
| **filled (adj. entry)** | 347 | 42.9 | +12,829.44 | 2,534.81 | **+10,294.63** | 1.60 | **+29.67** |
| filled @ baseline prices | 347 | 42.9 | +12,819.94 | 2,534.81 | +10,285.13 | 1.60 | +29.64 |
| missed @ baseline prices | 4 | 100.0 | +598.99 | 30.52 | +568.47 | inf | +142.12 |

- **Fill rate 98.9%** (347/351). Delay: 343 filled on the entry
  bar itself, 4 one bar later, none needed bars 3–4 of the window.
  Zero fills after the baseline exit.
- Entry-price improvement from filling at the limit instead of
  the next open: **+$9.50 total** — negligible, because the
  signal-bar close and the next open are nearly the same price.
- **Selection gap is real but tiny-n**: all 4 missed trades were
  winners, expectancy $142.12 vs $29.64 for filled-at-baseline
  (gap −$112.48/trade). That is exactly the adverse-selection
  signature — the trades that never came back through the limit
  ran away in our favour — but at 4 trades it costs only 5.2% of
  baseline net.
- Filled-book expectancy $29.67 = **95.9% of baseline** $30.92.
- By underlying: dow fill rate 98.3% (227/231; all 4 misses are
  dow), filled net +$6,693.33, filled expectancy $29.49 vs missed
  $142.12. hammer fill rate 100% (120/120), filled net +$3,601.29
  (improvement +$0.05), expectancy $30.01.
- By side: longs 98.6% filled (209/212), filled net +$5,122.49,
  expectancy $24.51 vs missed $97.08; shorts 99.3% (138/139),
  filled net +$5,172.13, expectancy $37.48 vs missed $277.23
  (single missed short).

## Taker sensitivity (11bp RT)

Same fills (fill logic is price-only): baseline net +$10,236.80
(PF 1.59, expectancy $29.16); filled book net +$9,689.69, gross
+$12,772.34, fees $3,082.65, PF 1.55, expectancy $27.92 = 95.7%
of baseline; missed +$556.59. Cost model does not change the read.

## Verdict

Gate **PASS**: fill rate 98.9% ≥ 60% and filled expectancy ratio
0.959 ≥ 0.70, haircut model.

Honest qualifier — this PASS is weaker than it looks. A limit at
the signal-bar close is essentially at-the-market: on 1h bars the
entry bar's range almost always trades through the prior close
(343/347 fills on bar one), so the test mostly proves the limit
was not far away, not that a real ALO queue would fill the full
quantity at that price. **1h granularity caveat**: no queue
position, no partial fills, no intrabar sequencing; strict-through
on hourly OHLC assumes the whole baseline quantity fills at the
limit the moment the extreme prints. The adverse-selection signal
in the 4 misses (all winners, 4.8× expectancy) is the part to
remember: whatever fill friction exists beyond this model —
queue, partials, latency — will selectively remove winners, and
the 0.03%/side haircut has to cover that, not just fees. Exit leg
untested (kept at baseline). In-sample diagnostic on
selection-biased winners; not edge confirmation.
