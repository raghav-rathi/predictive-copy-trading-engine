# Backtest — winner_correlation_gate (batch 64)

Window t in [1773525600000, 1797170400000), BTC/ETH/HYPE 1h
(6568/6568/6566 bars), maker-haircut 9bp RT primary, taker 11bp
sensitivity. Full numbers in results.json.

Shifted mean pairwise rho (n=6397): mean 0.702, std 0.082,
min 0.491, p10 0.589, p25 0.648, median 0.696, p75 0.767,
p90 0.811, max 0.878; >0.5 on 99.7% of bars — these coins are
almost always highly correlated, so "diversified" here means
relatively-less-correlated, never uncorrelated. Last rho 0.728
vs expanding median 0.696 (vetoed regime at window end).
Gate bars: allowed 2766/6565 (42.1%), vetoed 3799, of which
335 warmup-vetoed.

## Books (haircut)
| Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Exp/trade |
|---|---|---|---|---|---|---|---|---|---|
| Ungated combined | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.82 | -3.4% | $30.92 |
| Gated low-rho combined | 158 | 40.5 | $2,976.70 | $4,203.47 | $1,226.77 | 1.41 | 1.28 | -2.6% | $18.84 |
| Ungated dow | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.30 | -5.1% | $31.40 |
| Gated dow | 105 | 41.9 | $2,244.85 | $3,043.63 | $798.78 | 1.50 | 1.17 | -5.7% | $21.38 |
| Ungated hammer | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | -3.9% | $30.01 |
| Gated hammer | 53 | 37.7 | $731.84 | $1,159.84 | $427.99 | 1.27 | 0.60 | -4.8% | $13.81 |

Taker sensitivity: ungated $10,236.80 (exp $29.16), gated
$2,694.66 (exp $17.05) — same verdict shape.

## Diagnostic split of ungated trades (partitions the book)
| Slice | Trades | Net | PF | Exp/trade |
|---|---|---|---|---|
| Combined allowed (low-rho) | 157 | $3,464.79 | 1.46 | $22.07 |
| Combined vetoed (high-rho) | 194 | $7,388.81 | 1.77 | $38.09 |
| dow allowed | 105 | $2,556.52 | 1.53 | $24.35 |
| dow vetoed | 126 | $4,695.84 | 1.78 | $37.27 |
| hammer allowed | 52 | $908.27 | 1.32 | $17.47 |
| hammer vetoed | 68 | $2,692.97 | 1.75 | $39.60 |

## Gate
FAIL on both conditions: expectancy $18.84 ≯ $30.92; net
retention 27.4% < 50%. Trade retention 45.0%, gated trades
158/351 (reported, not conditions).

## Reading
Two-sided finding: the winners earn MORE in high-correlation
regimes ($38.09 vetoed vs $22.07 allowed expectancy), on both
underlyings — the opposite of the diversification hypothesis.
Plausibly high rho proxies for trending/high-vol market-wide
moves that dow shorts and hammer reversals both feed on; but
batch 62 said low-vol entries were better, so rho is not simply
vol in disguise. Gate direction is NOT flipped after seeing
numbers: a high-rho gate would be a new pre-registration needing
OOS data, and with rho >0.5 on 99.7% of bars the axis has little
dynamic range. In-sample, selection-overlapping data (batch 61
caveat). Ungated book unchanged from batch 63 despite the extra
day: no new winner trades closed in the extension.
