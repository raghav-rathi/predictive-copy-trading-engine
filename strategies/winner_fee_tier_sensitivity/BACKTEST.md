# winner_fee_tier_sensitivity — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, win 42.0%, Sharpe 2.40, maxDD -3.4%.
Taker (11bp RT): net $8,760.91, PF 1.46. (Counted print is the
dow+hammer re-run extended 1 day from batch 75 — 1 new close
lost -$118.32; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Tier sweep (haircut book, per-trade notional qty*entry_px,
adjusted from the 9bp base; total notional $2,928,916.56,
implied base fee exactly 9.00bp): 3bp net $11,134.58
exp $30.59 PF 1.63; 9bp $9,377.23 / $25.76 / 1.50;
11bp $8,791.45 / $24.15 / 1.46 (vs the true taker re-run
$8,760.91 — the $30.54 gap is sizing-path feedback the linear
overlay cannot see); 15bp $7,619.88 / $20.93 / 1.39;
20bp $6,155.42 / $16.91 / 1.30; 30bp $3,226.51 / $8.86 / 1.14.
Breakeven 41.02bp RT pooled; dow 39.25bp (15bp net $4,678.33,
PF 1.36), hammer 44.43bp (15bp net $2,941.55, PF 1.43).
Batch 63 measured 47.47bp breakeven — the cushion is thinning
as the window extends, roughly -6.5bp over 13 batches, but it
remains ~3.7x the taker cost and ~4.6x the haircut model.

Verdict: **PASS** the pre-registered gate (15bp net > $0 by a
wide margin). Honest read: on this in-sample sample, cost
model error is not what kills this book — even 30bp RT leaves
PF 1.14. The binding risks are elsewhere: selection
(Bonferroni p~0.75, batch 62), Thursday concentration
(batch 76 companion diagnostic: 92.3% of dow net), and the
forward paper record. A linear fee overlay also cannot model
maker fill degradation. Forward paper remains the arbiter,
no sizing up.
