# Backtest — winner_bootstrap (batch 63)

Window t in [1773525600000, 1797084000000) (2026-03-14 22:00 UTC →
2026-12-12 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE
(6,544/6,544/6,542 bars), $10k/coin per underlying, funding off,
paper only. Baseline book under maker-haircut 9bp RT costs;
bootstrap resamples its closed trades (iid 20,000 draws seed
63001; week-block 10,000 draws seed 63002). Full numbers in
`results.json`.

## Baseline book (haircut)

Combined: 351 trades, win 43.6%, net $10,853.60, gross
$13,418.93, fees $2,565.33, PF 1.63, Sharpe 2.83, maxDD −3.4%,
expectancy $30.92/trade.

## Observed trade distribution

| Scope | n | Expectancy | SD | Median | Net |
|---|---|---|---|---|---|
| day_of_week_effect | 231 | $31.40 | $164.43 | −$22.01 | $7,252.36 |
| hammer | 120 | $30.01 | $201.00 | −$39.69 | $3,601.24 |
| combined | 351 | $30.92 | $177.49 | −$27.05 | $10,853.60 |

Median trade loses in every scope — the edge is a right-tail
phenomenon, which is exactly why a percentile interval (not a
normal approximation) was pre-registered.

## iid bootstrap (20,000 draws)

| Scope | CI95 expectancy | SE | P(exp ≤ 0) | CI95 net |
|---|---|---|---|---|
| day_of_week_effect | [$10.91, $52.92] | $10.71 | 0.0013 | [$2,520.00, $12,225.34] |
| hammer | [−$4.64, $67.66] | $18.31 | 0.0461 | [−$557.02, $8,119.42] |
| combined | **[$12.76, $49.85]** | $9.49 | **0.0004** | [$4,478.25, $17,496.70] |

## Calendar-week block bootstrap (10,000 draws, 39 weeks)

| Scope | Trades/week | CI95 expectancy | SE | P(exp ≤ 0) | CI95 net |
|---|---|---|---|---|---|
| day_of_week_effect | 5.9 | [$2.99, $60.69] | $14.80 | 0.0162 | [$699.62, $13,977.96] |
| hammer | 3.1 | [−$6.51, $69.18] | $19.07 | 0.0509 | [−$778.08, $8,200.00] |
| combined | 9.0 | [$6.73, $54.93] | $12.25 | 0.0051 | [$2,381.13, $19,392.32] |

## Gate verdict

**PASS** (pre-registered in CALIBRATION.md): 95% iid CI lower
bound for pooled expectancy $12.76 > $0.

## Reading

- Pooled expectancy is ~3.3 iid SEs from zero (P ≤ 0 in 0.04%
  of resamples); under week-block resampling it is ~2.5 SEs
  (P = 0.51%) — dependence widens the interval by ~29% on SE,
  as expected, but does not change the sign conclusion. The
  in-sample edge is broad-based across weeks, not a handful of
  trades or one hot month.
- Hammer alone does NOT clear zero at 95% under either scheme
  (iid lower −$4.64, block −$6.51; P ≈ 5%): at n = 120 with
  SD $201 it is the weak leg statistically, despite a similar
  point expectancy. day_of_week_effect clears under both.
  Pooling is what carries the gate — stated plainly.
- **Selection caveat is binding**: winners picked from ~670
  strategies on overlapping data; batch 62 Bonferroni
  p = 0.7457 already killed the significance claim. Bootstrap
  conditions on this sample and cannot repair selection — a
  PASS here means "not obviously a few lucky trades in-sample",
  and forward paper remains the only decision path. Dollar PnL
  at compounded sizing also overweights the recent regime
  (CALIBRATION.md).
