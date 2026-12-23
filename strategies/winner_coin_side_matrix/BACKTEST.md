# winner_coin_side_matrix — backtest (batch 74)

Window t in [1773525600000, 1798034400000); bars BTC/ETH 6808,
HYPE 6806. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Counted print is the
dow+hammer re-run extended 1 day from batch 73 — no new closes,
print identical; NOT new alpha. This diagnostic partitions the
same trades and is never double-counted.)

Haircut coin x side matrix (side values "long"/"short" as
written by strategies/backtest.py; 0 unknown):

| cell | n | net | exp | win% | PF |
|---|---|---|---|---|---|
| BTC/long | 70 | -$142.93 | -$2.04 | 34.3 | 0.96 |
| BTC/short | 47 | +$1,788.54 | $38.05 | 44.7 | 1.83 |
| ETH/long | 74 | +$4,263.45 | $57.61 | 47.3 | 2.21 |
| ETH/short | 47 | +$1,806.30 | $38.43 | 51.1 | 1.76 |
| HYPE/long | 74 | +$624.96 | $8.45 | 35.1 | 1.15 |
| HYPE/short | 49 | +$1,414.84 | $28.87 | 46.9 | 1.66 |

Coin totals: BTC +$1,645.61 (n=117, PF 1.27), ETH +$6,069.75
(n=121, PF 2.03), HYPE +$2,039.80 (n=123, PF 1.33). Side
totals: long +$4,745.48 (n=218, exp $21.77, PF 1.41), short
+$5,009.68 (n=143, exp $35.03, PF 1.75). Taker: same 5/6
positive, worst BTC/long -$288.57 (3.2% of taker net).

Verdict: **PASS** the pre-registered gate (5/6 cells positive
>= 4; worst-cell loss share 1.5% <= 25%). Honest read: the
joint matrix is genuinely broad — only BTC/long bleeds, and
barely — but breadth is not evenness: ETH/long alone is ~44%
of pooled net, ETH is 62% of net on a third of trades, and
shorts carry higher expectancy on fewer trades, consistent
with dow's Thursday-short concentration. None of this undoes
selection: Bonferroni p~0.75 (batch 62) stands, forward paper
remains the arbiter, no sizing up.
