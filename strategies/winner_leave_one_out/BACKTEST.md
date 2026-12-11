# Backtest — winner_leave_one_out (batch 62)

Window t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC →
2026-12-11 14:00 UTC excl. (BTC/ETH 6,520 bars, HYPE 6,518).
Hyperliquid 1h, $10k/coin per underlying, funding off, paper only.
Primary cost model: maker-with-adverse-selection-haircut, 9bp RT
(0.015% fee + 0.03% haircut per side, `cascade_filter_v2/risk.py`
configs). Taker 11bp RT as sensitivity. Gate pre-registered in
CALIBRATION.md before this run.

**Diagnostic labelling:** the baseline combined book below is the
only counted book. Every contribution / leave-one-out / top-k
number after it re-slices the SAME 351 pooled haircut trades —
the slices overlap, are not additive, and must not be
double-counted as separate books or added to the baseline.
Exclusions are arithmetic on closed trades, not reruns (no
replacement trades, no re-sizing; for coins arithmetic = rerun,
independent $10k books). Slice rows therefore carry no
Sharpe/maxDD — a slice has no equity curve.

## Baseline winners (the counted book)

| Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| day_of_week_effect (haircut) | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.31 | −5.1% | $31.40 |
| hammer (haircut) | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | −3.9% | $30.01 |
| **Combined (haircut)** | **351** | **43.6** | **$10,853.60** | **$13,418.93** | **$2,565.33** | **1.63** | **2.83** | **−3.4%** | **$30.92** |
| Combined (taker 11bp) | 351 | 43.6 | $10,236.80 | $13,356.58 | $3,119.78 | 1.59 | 2.68 | −3.5% | $29.16 |

Vs batch 61 (window one day shorter): +3 day_of_week_effect
trades, +$686.51 combined net; hammer identical (no new closed
trades). The extra day helped; nothing here is a re-print of a
different book.

## Contribution tables (diagnostic slices of the 351 trades)

Per coin:

| Coin | Trades | Win% | Net | Share of net | PF | Expectancy |
|---|---:|---:|---:|---:|---:|---:|
| BTC | 114 | 39.5 | $1,994.62 | 18.4% | 1.34 | $17.50 |
| ETH | 118 | 50.0 | $6,419.35 | 59.1% | 2.16 | $54.40 |
| HYPE | 119 | 41.2 | $2,439.63 | 22.5% | 1.42 | $20.50 |

ETH carries 59.1% of net on a third of the trades — the single
biggest concentration in the book. All three coins are positive.

Per entry weekday (UTC):

| Weekday | Trades | Win% | Net | Share of net | PF | Expectancy |
|---|---:|---:|---:|---:|---:|---:|
| Mon | 128 | 39.1 | $1,817.85 | 16.7% | 1.28 | $14.20 |
| Tue | 20 | 40.0 | $1,409.77 | 13.0% | 2.21 | $70.49 |
| Wed | 26 | 34.6 | $216.47 | 2.0% | 1.14 | $8.33 |
| Thu | 131 | 50.4 | $6,462.58 | 59.5% | 2.17 | $49.33 |
| Fri | 17 | 29.4 | $-667.36 | -6.1% | 0.43 | $-39.26 |
| Sat | 19 | 68.4 | $2,145.49 | 19.8% | 5.13 | $112.92 |
| Sun | 10 | 20.0 | $-531.20 | -4.9% | 0.28 | $-53.12 |

Thursday entries (the day_of_week_effect short leg, by
construction) carry 59.5% of net; Monday entries (the long leg)
only 16.7% on nearly as many trades. Fri/Sun entries — hammer-only
territory, small n — net-lose. Sat's PF 5.13 on 19 trades is
small-sample noise until proven otherwise.

Per entry month (UTC):

| Month | Trades | Win% | Net | Share of net | PF | Expectancy |
|---|---:|---:|---:|---:|---:|---:|
| 2026-03 | 17 | 64.7 | $1,331.87 | 12.3% | 4.48 | $78.35 |
| 2026-04 | 45 | 53.3 | $3,338.34 | 30.8% | 3.43 | $74.19 |
| 2026-05 | 37 | 24.3 | $-1,132.94 | -10.4% | 0.55 | $-30.62 |
| 2026-06 | 36 | 58.3 | $2,327.49 | 21.4% | 2.81 | $64.65 |
| 2026-07 | 42 | 28.6 | $-32.00 | -0.3% | 0.99 | $-0.76 |
| 2026-08 | 41 | 46.3 | $1,007.97 | 9.3% | 1.43 | $24.58 |
| 2026-09 | 42 | 33.3 | $150.87 | 1.4% | 1.06 | $3.59 |
| 2026-10 | 39 | 48.7 | $1,067.25 | 9.8% | 1.57 | $27.37 |
| 2026-11 | 39 | 41.0 | $1,008.48 | 9.3% | 1.49 | $25.86 |
| 2026-12 | 13 | 61.5 | $1,786.27 | 16.5% | 4.62 | $137.41 |

No single month dominates (largest: 2026-04, 30.8%); two of ten
months net-lose. Note 2026-03 and 2026-12 are partial months.

## Leave-one-out (diagnostic; kept net after removing the bucket)

| Exclusion | Removed trades | Removed net | Kept trades | Kept net | Kept PF | Kept expectancy |
|---|---:|---:|---:|---:|---:|---:|
| minus BTC | 114 | $1,994.62 | 237 | $8,858.98 | 1.78 | $37.38 |
| minus ETH | 118 | $6,419.35 | 233 | $4,434.25 | 1.38 | $19.03 |
| minus HYPE | 119 | $2,439.63 | 232 | $8,413.97 | 1.74 | $36.27 |
| minus Mon | 128 | $1,817.85 | 223 | $9,035.75 | 1.85 | $40.52 |
| minus Tue | 20 | $1,409.77 | 331 | $9,443.83 | 1.59 | $28.53 |
| minus Wed | 26 | $216.47 | 325 | $10,637.13 | 1.68 | $32.73 |
| minus Thu | 131 | $6,462.58 | 220 | $4,391.02 | 1.37 | $19.96 |
| minus Fri | 17 | $-667.36 | 334 | $11,520.96 | 1.72 | $34.49 |
| minus Sat | 19 | $2,145.49 | 332 | $8,708.11 | 1.52 | $26.23 |
| minus Sun | 10 | $-531.20 | 341 | $11,384.80 | 1.69 | $33.39 |
| minus 2026-03 | 17 | $1,331.87 | 334 | $9,521.73 | 1.57 | $28.51 |
| minus 2026-04 | 45 | $3,338.34 | 306 | $7,515.26 | 1.47 | $24.56 |
| minus 2026-05 | 37 | $-1,132.94 | 314 | $11,986.54 | 1.81 | $38.17 |
| minus 2026-06 | 36 | $2,327.49 | 315 | $8,526.11 | 1.53 | $27.07 |
| minus 2026-07 | 42 | $-32.00 | 309 | $10,885.60 | 1.74 | $35.23 |
| minus 2026-08 | 41 | $1,007.97 | 310 | $9,845.63 | 1.66 | $31.76 |
| minus 2026-09 | 42 | $150.87 | 309 | $10,702.73 | 1.72 | $34.64 |
| minus 2026-10 | 39 | $1,067.25 | 312 | $9,786.35 | 1.64 | $31.37 |
| minus 2026-11 | 39 | $1,008.48 | 312 | $9,845.12 | 1.65 | $31.55 |
| minus 2026-12 | 13 | $1,786.27 | 338 | $9,067.33 | 1.54 | $26.83 |

No single exclusion flips the book: the worst are minus-Thu
(kept $4,391.02) and minus-ETH (kept $4,434.25) — each still
comfortably positive, PF 1.37–1.38. Breadth across buckets is
real, even though ETH and Thursday each carry ~59%.

## Top-k trade concentration (diagnostic)

| k | Top-k net | Share of combined net | Smallest in top-k |
|---:|---:|---:|---:|
| 5 | $3,831.08 | 35.3% | $553.12 |
| 10 | $6,404.71 | 59.0% | $483.06 |

Ten trades — 2.8% of the 351 — carry 59.0% of the entire net.
The other 341 trades net +$4,448.89 combined.

## Gate verdict: FAIL

1. No single exclusion (coin/weekday/month) flips combined net
   negative ✓ — worst kept net +$4,391.02 (minus Thu).
2. Top-10 trades < 50% of combined net ✗ — **59.0%**.

**Honest reading.** The book is broad across buckets but
concentrated across trades: bucket-level fragility (one coin,
one weekday, one month) is NOT what ails it — ETH and Thursday
each carry ~59% yet removing either leaves +$4.4k. Trade-level
fragility is: the edge as measured is ten fat winners
(≥ $483 each) on top of a much thinner base. That is exactly
the return shape a ~670-strategy search selects for, so this
FAIL compounds batch 61's selection caveat rather than
contradicting its PASS: timing is not luck-like, but the
magnitude rests on few trades. Forward paper needs to produce
its own fat winners; if it only produces the base rate
(~$13/trade ex-top-10), the book is roughly a third as good as
the in-sample print. No gate re-cutting: 59.0% > 50% is a FAIL.
