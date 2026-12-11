# Backtest — funding_overlay_winners (batch 62, diagnostic)

Window t in [1773525600000, 1796997600000). Trade extraction
identical to winner_placebo: `day_of_week_effect` + `hammer`,
BTC/ETH/HYPE 1h, maker-haircut cost model (0.015% fee + 0.03%
haircut per side = **9bp round trip**), funding excluded from
net. Entry-hour funding joined exactly (351/351 trades matched,
0 missing). Pre-registered filter: skip entries paying
> 0.001%/hr (1e-5/hr) against the position at entry.
**Diagnostic only** — gated = ungated closed trades minus
filtered ones, no re-simulation; not double-counted.

## Combined book

| Book | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Expectancy $ | Max DD $* | Est. hold funding $† |
|---|---|---|---|---|---|---|---|---|---|
| Ungated | 351 | 43.6 | 10,853.60 | 13,418.93 | 2,565.33 | 1.63 | 30.92 | -2,057.28 | -98.84 |
| Gated | 197 | 48.2 | 8,706.76 | 10,079.77 | 1,373.01 | 1.98 | 44.20 | -1,379.30 | +100.12 |

*Max DD on cumulative trade net sorted by exit (diagnostic
pool, not an equity curve). †Supplementary estimate, not in net.

## Expectancy split by entry funding vs side

| Bucket | Trades | Win% | Net $ | PF | Expectancy $ | Est. hold funding $ |
|---|---|---|---|---|---|---|
| Receiving (paid < 0) | 143 | 47.6 | 5,342.86 | 1.79 | 37.36 | +105.88 |
| Paying ≤ 0.001%/hr | 54 | 50.0 | 3,363.90 | 2.59 | 62.29 | -5.76 |
| Paying > 0.001%/hr (filtered) | 154 | 37.7 | 2,146.84 | 1.26 | 13.94 | -198.96 |

Entry funding does sort expectancy (expensive-paying entries
are the worst bucket), but not monotonically — small-paying
entries beat receiving ones — and the filtered bucket is still
net-positive in aggregate. The filter removes 44% of trades.

## Per slug / coin / side (ungated → gated)

| Slice | Trades | Net $ | Expectancy $ |
|---|---|---|---|
| day_of_week_effect | 231 → 148 | 7,252.36 → 7,435.31 | 31.40 → 50.24 |
| hammer | 120 → 49 | 3,601.24 → 1,271.45 | 30.01 → 25.95 |
| BTC | 114 → 71 | 1,994.62 → 3,468.52 | 17.50 → 48.85 |
| ETH | 118 → 68 | 6,419.35 → 3,831.66 | 54.40 → 56.35 |
| HYPE | 119 → 58 | 2,439.63 → 1,406.58 | 20.50 → 24.25 |
| Long | 212 → 66 | 5,401.64 → 3,912.91 | 25.48 → 59.29 |
| Short | 139 → 131 | 5,451.96 → 4,793.85 | 39.22 → 36.59 |

The filter mostly vetoes longs (146 of 212) — positive funding
is the norm, so longs usually pay — and it helps dow/BTC while
hurting hammer. Inconsistent across slices = not a robust
overlay at this threshold.

Prior-hour sensitivity (funding stamped entry_t − 1h): gated
210 trades, net $9,132.56, expectancy $43.49 — same verdict.

## Gate

Pre-registered (CALIBRATION.md): PASS only if gated net AND
gated expectancy both exceed ungated. **FAIL**: expectancy
$44.20 > $30.92 ✓, but net $8,706.76 < $10,853.60 ✗.

Honest reading: paying >0.001%/hr at entry marks weaker trades
(expectancy $13.94 vs $30.92 book), so funding carries some
signal — but as a hard veto at this threshold it throws away
+$2,146.84 of net to buy expectancy. A live veto would also
free slots for later entries (unmodelled here), so this
diagnostic cannot settle whether a re-simulated veto helps;
it does settle that the naive post-hoc filter is not a free
win. Estimated hold funding for the whole book is only
-$98.84 — funding cost itself is not what is eating these
strategies; fees ($2,565.33) are 26x larger.
