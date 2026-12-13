# Winner side split — backtest (batch 64, real cache numbers)

Window [1773525600000, 1797170400000): 2026-03-14 22:00 →
2026-12-13 14:00 UTC excl. (BTC/ETH 6,568 bars, HYPE 6,566).
Primary cost model maker-haircut 9bp RT; taker 11bp sensitivity.
Pooled book identical to batch 62/63's counted print: 351
trades, gross +$13,418.93, fees $2,565.33, net +$10,853.60,
PF 1.63, win 43.6%, expectancy +$30.92 (Sharpe 2.82, maxDD
−3.4%) — the extra day closed no new trades. dow: 231 trades,
+$7,252.36, PF 1.67. hammer: 120 trades, +$3,601.24, PF 1.56.

## Per side (haircut; both underlyings pooled)

| side | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| long | 212 | 40.1 | +7,084.52 | 1,682.89 | **+5,401.64** | 1.49 | +25.48 |
| short | 139 | 48.9 | +6,334.41 | 882.44 | **+5,451.96** | 1.87 | +39.22 |

Per-side nets sum to the pooled +$10,853.60 (partition checked
in-run, exact). Near-perfect 50/50 split of net by side.

## Per (slug, side) cell (haircut)

| cell | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| dow\|long (Mon) | 114 | 36.8 | +2,071.59 | 964.61 | +1,106.98 | 1.19 | +9.71 |
| dow\|short (Thu) | 117 | 52.1 | +6,847.20 | 701.82 | **+6,145.38** | 2.27 | +52.52 |
| hammer\|long | 98 | 43.9 | +5,012.93 | 718.27 | **+4,294.66** | 1.86 | +43.82 |
| hammer\|short | 22 | 31.8 | −512.79 | 180.63 | **−693.42** | 0.51 | −31.52 |

The pooled balance is compositional, not per-strategy balance:
each slug has one strong side (dow shorts = 85% of dow net;
hammer longs = 119% of hammer net) and one weak/losing side.
hammer shorts lose gross, not just after fees — same sign as
the registry note (longs +$4,398 vs shorts −$732).

## Leave-one-side-out (haircut)

| book | trades | net $ | PF | expectancy $ |
|---|---|---|---|---|
| excl long (= shorts) | 139 | +5,451.96 | 1.87 | +39.22 |
| excl short (= longs) | 212 | +5,401.64 | 1.49 | +25.48 |

LOSO books are exactly the opposite side's partition (overlap
caveat: not independent books, never additive).

## Taker sensitivity (11bp RT)

Same signs everywhere: pooled +$10,236.80 (PF 1.59); long
+$5,030.69 / short +$5,206.11; cells dow|long +$904.36,
dow|short +$5,938.47, hammer|long +$4,126.33, hammer|short
−$732.37. Cost model does not change the read.

## Verdict

Gate **PASS**: both pooled sides net-positive (+$5,402 /
+$5,452) and each slug has a ≥30-trade net-positive side
(dow short 117 trades; hammer long 98). Honest qualifier: the
two-sidedness is a portfolio composition effect — dow is a
short-Thursday book with a thin Monday long, hammer is a
long-only book whose shorts lose gross. The pooled book is
balanced; neither ingredient is. In-sample diagnostic on
selection-biased winners; forward paper remains the arbiter.
