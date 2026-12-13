# Backtest — winner_volume_gate (batch 64)

Window t in [1773525600000, 1797170400000), BTC/ETH/HYPE 1h
(6568/6568/6566 bars), maker-haircut 9bp RT primary, taker 11bp
sensitivity. Full numbers in results.json. Allowed bars:
BTC 3335/6568 (50.8%), ETH 3209 (48.9%), HYPE 3198 (48.7%),
including the first 168 warmup-allowed bars per coin.

## Books (haircut)
| Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Exp/trade |
|---|---|---|---|---|---|---|---|---|---|
| Ungated combined | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.82 | -3.4% | $30.92 |
| Gated high-volume combined | 151 | 45.0 | $5,213.36 | $6,015.54 | $802.18 | 1.75 | 2.29 | -2.3% | $34.53 |
| Ungated dow | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.30 | -5.1% | $31.40 |
| Gated dow | 99 | 47.5 | $3,769.98 | $4,258.87 | $488.89 | 1.90 | 1.96 | -5.4% | $38.08 |
| Ungated hammer | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | -3.9% | $30.01 |
| Gated hammer | 52 | 40.4 | $1,443.38 | $1,756.67 | $313.29 | 1.52 | 1.17 | -3.3% | $27.76 |

Taker sensitivity: ungated $10,236.80 (exp $29.16), gated
$5,025.47 (exp $33.28) — same verdict shape.

## Diagnostic split of ungated trades (partitions the book)
| Slice | Trades | Net | PF | Exp/trade |
|---|---|---|---|---|
| Combined allowed (high-vol) | 151 | $5,556.60 | 1.75 | $36.80 |
| Combined vetoed (low-vol) | 200 | $5,297.00 | 1.54 | $26.48 |
| dow allowed | 99 | $4,008.17 | 1.90 | $40.49 |
| dow vetoed | 132 | $3,244.20 | 1.51 | $24.58 |
| hammer allowed | 52 | $1,548.43 | 1.53 | $29.78 |
| hammer vetoed | 68 | $2,052.80 | 1.59 | $30.19 |

## Gate
FAIL: expectancy $34.53 > $30.92 (condition 1 met), but net
retention 48.0% < 50% (condition 2 missed, narrowly). Trade
retention 43.0% (reported, not a condition).

## Reading
High-volume entries do carry better expectancy combined
($36.80 vs $26.48 diagnostic), but it is a dow effect
($40.49 vs $24.58); hammer is volume-flat ($29.78 vs $30.19).
The gate discards slightly more than half the net, so it fails
the pre-registered bar — no threshold re-picking after the fact.
Contrast batch 62 (vol gate PASS, shared axis) and batch 63
(trend gate FAIL, split axis): volume is dow-only. A dow-only
volume filter would be a new pre-registration needing OOS data.
In-sample, selection-overlapping data (batch 61 caveat). Note the
ungated book is unchanged from batch 63 despite the extra day:
no new winner trades closed in the extension.
