# Dow weekday profile — backtest (batch 64, real cache numbers)

Window [1773525600000, 1797170400000): 2026-03-14 22:00 →
2026-12-13 14:00 UTC excl. (BTC/ETH 6,568 bars, HYPE 6,566).
Primary cost model maker-haircut 9bp RT; taker 11bp sensitivity.
Pooled book identical to batch 62/63's counted print: 351
trades, gross +$13,418.93, fees $2,565.33, net +$10,853.60,
PF 1.63 (Sharpe 2.82, maxDD −3.4%) — the extra day closed no
new trades. dow: 231 trades, gross +$8,918.79, fees $1,666.43,
net +$7,252.36, PF 1.67, win 44.6%, expectancy +$31.40.
hammer: 120 trades, net +$3,601.24, PF 1.56.

## dow per entry weekday (haircut, UTC)

| weekday | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| Mon (long) | 114 | 36.8 | +2,071.59 | 964.61 | +1,106.98 | 1.19 | +9.71 |
| Tue | 0 | — | 0.00 | 0.00 | 0.00 | — | — |
| Wed | 0 | — | 0.00 | 0.00 | 0.00 | — | — |
| Thu (short) | 117 | 52.1 | +6,847.20 | 701.82 | **+6,145.38** | 2.27 | +52.52 |
| Fri | 0 | — | 0.00 | 0.00 | 0.00 | — | — |
| Sat | 0 | — | 0.00 | 0.00 | 0.00 | — | — |
| Sun | 0 | — | 0.00 | 0.00 | 0.00 | — | — |

Weekday nets sum to dow's +$7,252.36 (partition checked
in-run, exact). Only Mon/Thu are populated — by construction.

## Ex-Thursday / Thursday-only (haircut)

| book | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| ex-Thu (= Mon leg) | 114 | 36.8 | +2,071.59 | 964.61 | +1,106.98 | 1.19 | +9.71 |
| Thu only | 117 | 52.1 | +6,847.20 | 701.82 | +6,145.38 | 2.27 | +52.52 |

**Thursday share of dow net: 84.7%** (taker: 86.8%). The
Monday leg is net-positive but thin (PF 1.19, expectancy
+$9.71 on ~$8.46/trade fees — fees eat 47% of its gross).

## hammer control per entry weekday (haircut, UTC)

| weekday | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| Mon | 14 | 57.1 | +814.76 | 103.89 | +710.87 | 2.21 | +50.78 |
| Tue | 20 | 40.0 | +1,537.74 | 127.97 | +1,409.77 | 2.21 | +70.49 |
| Wed | 26 | 34.6 | +378.80 | 162.33 | +216.47 | 1.14 | +8.33 |
| Thu | 14 | 35.7 | +398.90 | 81.70 | +317.20 | 1.48 | +22.66 |
| Fri | 17 | 29.4 | −559.68 | 107.68 | −667.36 | 0.43 | −39.26 |
| Sat | 19 | 68.4 | +2,332.81 | 187.33 | +2,145.49 | 5.13 | +112.92 |
| Sun | 10 | 20.0 | −403.20 | 128.00 | −531.20 | 0.28 | −53.12 |

Control read: hammer populates all 7 weekdays, 5/7 positive —
but Saturday alone is 60% of hammer net on 19 trades (PF
5.13), so even the unconstrained profile is concentrated;
small per-weekday cells are noise-prone either way.

## Taker sensitivity (11bp RT)

Same read: dow net +$6,842.84 (Mon +$904.36 PF 1.15, Thu
+$5,938.47 PF 2.21, Thursday share 86.8%); hammer +$3,393.96
with the same 5/7-positive weekday pattern. Cost model does
not change the verdict.

## Verdict

Gate **FAIL** (not a broad calendar effect): ex-Thursday is
net-positive (+$1,106.98) but only 2/7 weekdays are positive
— and by construction dow can only ever populate Mon/Thu, so
the ≥3-weekday breadth condition is structurally unreachable
for the shipped two-leg design. Substantive answer: yes, it
is mostly Thursday — 84.7% of dow net, PF 2.27 vs Monday's
1.19 — with a real but thin Monday leg underneath. Treat dow
as a Thursday-short strategy with a Monday kicker, not a
weekday-seasonality book. In-sample diagnostic on
selection-biased winners; forward paper remains the arbiter.
