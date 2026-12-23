# winner_consecutive_wins — backtest (batch 74)

Window t in [1773525600000, 1798034400000); bars BTC/ETH 6808,
HYPE 6806. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Counted print is the
dow+hammer re-run extended 1 day from batch 73 — no new closes,
print identical; NOT new alpha. This diagnostic re-slices the
same trades and is never double-counted.)

Haircut win streaks (exit-time order, net>0 wins, zero/loss
breaks): pooled longest 7 trades (+$1,777.98), top streak PnL
$2,126.39 over 4 trades = 21.8% of pooled net, 63 streaks
total, 30 >= 3, 5 >= 5. Iid expected longest at the observed
42.4% win rate (seeded Monte Carlo simulation, 10,000 sims,
seed 74): mean 6.43, p95 9.0 — observed 7 sits inside the iid
range. Per underlying: dow longest 8 (+$1,225.07), top
$1,573.28 (3 trades, 16.1% of pooled net), 20 streaks >= 3,
5 >= 5, iid expected 6.03; hammer longest 4 (+$1,097.49), top
$1,182.80 (a single trade, 12.1%), 7 >= 3, 0 >= 5, iid
expected 5.01 — hammer's longest streak is BELOW iid
expectation. Taker: pooled longest still 7, top share 23.2%.

Verdict: **FAIL** the pre-registered gate (longest 7 < 8;
top-streak share 21.8% <= 25% passes its leg). Honest read:
wins do not cluster beyond chance — the longest run is what
iid flips at this win rate predict — while batch 73 found a
17-trade losing streak. That asymmetry (losses cluster, wins
don't) is the real information here and argues for sizing
that survives loss clustering rather than expecting hot runs
to bail the book out. Selection caveat stands: Bonferroni
p~0.75 (batch 62), forward paper remains the arbiter, no
sizing up.
