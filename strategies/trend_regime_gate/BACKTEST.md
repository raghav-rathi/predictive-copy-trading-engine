# Backtest — trend_regime_gate (batch 63)

Window t in [1773525600000, 1797084000000), BTC/ETH/HYPE 1h
(6544/6544/6542 bars), maker-haircut 9bp RT primary, taker 11bp
sensitivity. Full numbers in results.json.

## Books (haircut)
| Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Exp/trade |
|---|---|---|---|---|---|---|---|---|---|
| Ungated combined | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.83 | -3.4% | $30.92 |
| Gated aligned combined | 149 | 44.3 | $4,600.93 | $5,651.54 | $1,050.61 | 1.69 | 1.93 | -2.2% | $30.88 |
| Ungated dow | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.31 | -5.1% | $31.40 |
| Gated dow | 112 | 42.9 | $2,299.96 | $3,061.01 | $761.05 | 1.45 | 1.18 | -6.6% | $20.54 |
| Ungated hammer | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | -3.9% | $30.01 |
| Gated hammer | 37 | 48.6 | $2,300.96 | $2,590.53 | $289.56 | 2.45 | 1.99 | -1.9% | $62.19 |

Taker sensitivity: ungated $10,236.80 (exp $29.16), gated
$4,358.06 (exp $29.25) — same verdict shape.

## Diagnostic split of ungated trades (partitions the book)
| Slice | Trades | Net | PF | Exp/trade |
|---|---|---|---|---|
| Combined aligned | 148 | $4,612.19 | 1.64 | $31.16 |
| Combined anti | 196 | $5,906.29 | 1.60 | $30.13 |
| Combined unknown (warmup) | 7 | $335.12 | 2.49 | $47.87 |
| dow aligned | 112 | $2,564.70 | 1.46 | $22.90 |
| dow anti | 113 | $4,275.57 | 1.83 | $37.84 |
| hammer aligned | 36 | $2,047.48 | 2.22 | $56.87 |
| hammer anti | 83 | $1,630.72 | 1.35 | $19.65 |

## Gate
FAIL: expectancy $30.88 ≯ $30.92; net retention 42.4% < 50%;
trade retention 42.5% ≥ 40%.

## Reading
Trend alignment is not a combined-book effect: hammer (a
reversal-pattern long mostly) earns aligned, dow (Thursday
shorts) earns anti-aligned — consistent with dow shorts firing
into uptrends that then roll over. Net retention fails because
the gate discards the majority of dow's profit. Contrast batch
62: the vol gate passed on both underlyings' shared axis; trend
is not shared. In-sample, selection-overlapping data (batch 61
caveat); hammer-only trend gating is a hypothesis, not a result.
