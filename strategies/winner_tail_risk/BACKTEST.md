# Winner tail risk — backtest (batch 64, real cache numbers)

Window [1773525600000, 1797170400000): 2026-03-14 22:00 ->
2026-12-13 14:00 UTC excl. (BTC/ETH 6,568 bars, HYPE 6,566).
Primary cost model maker-haircut 9bp RT; taker 11bp sensitivity.
Pooled book unchanged from batch 63 (extension added no closed
trades): 351 trades, win 43.6%, gross +$13,418.93, fees
$2,565.33, net **+$10,853.60**, PF 1.63, Sharpe 2.82, maxDD
-3.4%, expectancy $30.92/trade. Taker: gross +$13,356.58, fees
$3,119.78, net +$10,236.80, PF 1.59, Sharpe 2.67, maxDD -3.5%,
expectancy $29.16.

## Trade tails

| metric | haircut 9bp | taker 11bp |
|---|---|---|
| expectancy / median trade | $30.92 / -$27.05 | $29.16 / -$28.01 |
| worst / best trade | -$137.07 / +$1,182.80 | -$138.87 / +$1,175.72 |
| CVaR95 per trade (k=18) | **-$131.82** | -$133.20 |
| CVaR99 per trade (k=4) | -$135.38 | -$136.50 |
| worst-10 loss / gross losses | $1,342.48 / $17,229.13 = **7.8%** | $1,355.01 / $17,470.31 = 7.8% |
| skew / excess kurtosis | +1.95 / 6.06 | +1.95 / 6.06 |
| trade PnL std | $177.24 | $176.41 |

Per slug (haircut): dow 231 trades, net +$7,252.36, exp $31.40,
CVaR95 -$131.09, worst-10 share 12.2%, skew +1.36; hammer 120
trades, net +$3,601.24, exp $30.01, CVaR95 -$133.28, worst-10
share 19.9%, skew +2.52. (Partition of the same trades.)

Read: the left tail is **stop-truncated and flat** — CVaR99
(-$135) barely differs from CVaR95 (-$132) and the worst trade
(-$137); losses pile up at the risk cap rather than extending.
The right tail does the extending (best +$1,183, skew +1.95):
this is a many-small-losses / few-large-wins book (median trade
-$27). Loss concentration is a non-issue (7.8% << 40%); tail
depth vs per-trade edge is the binding constraint.

## Daily equity (275 UTC days, 274 returns; $60k pooled start)

| metric | haircut | taker |
|---|---|---|
| max single-day loss | -$487.23 (-0.73%, 2026-08-24) | -$490.78 (-0.74%, same day) |
| worst exit-day realised | -$487.23 (2026-08-24) | -$490.78 |
| best day | +$2,209.67 | +$2,208.19 |
| downside deviation (ann.) | 3.4% | 3.5% |
| Sortino (ann., MAR 0) | 6.62 | 6.17 |
| gain-to-pain (daily rets) | 0.71 | 0.65 |
| positive days | 33.2% | 32.8% |

Gain-to-pain < 1 with Sortino 6.6 is the same shape at daily
frequency: most days bleed a little, gains arrive in bursts.

## Verdict

Gate **FAIL**: CVaR95 -$131.82 is not > -3x expectancy
(-$92.77) — tail depth is 4.3x per-trade edge — even though
worst-10 share 7.8% passes the <40% leg easily. Honest read:
the gate's first leg is really a statement that expectancy is
thin relative to the (capped) loss size, i.e. the book needs
~4.3 average trades to pay for one tail trade. That is a sizing
fact, not a blow-up warning: no single trade or day can hurt
much (worst day -0.73% of pooled equity). In-sample diagnostic
on selection-biased winners; forward paper remains the arbiter.
