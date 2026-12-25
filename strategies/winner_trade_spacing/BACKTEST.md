# winner_trade_spacing — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, win 42.0%, Sharpe 2.40, maxDD -3.4%.
Taker (11bp RT): net $8,760.91, gross $11,966.62, fees
$3,205.72, PF 1.46; entry times are identical under both cost
models, so spacing is unchanged. (Counted print is the
dow+hammer re-run extended 1 day from batch 75 — 1 new dow
close lost -$118.32; NOT new alpha. This diagnostic is on the
same trades and is not double-counted.)

Haircut spacing (inter-arrival hours): pooled entries=364,
mean 18.51h, median 1.00h, std 25.53h, CV 1.379, B 0.159,
48.5% of gaps <1h, 0% >7d, max gap 96h. Dow: mean 27.77h,
median 0h, CV 1.448, 66.9% <1h. Hammer: mean 54.65h, median
46.5h, CV 0.919, 10.8% <1h, 3.3% >7d, max 267h. Per coin:
BTC CV 0.495, ETH 0.528, HYPE 0.579 (medians 60-63h).

Verdict: **FAIL** the pre-registered gate (pooled CV 1.379 >
1.20). Honest read: the pooled book's entries are bursty
relative to Poisson, but the mechanism is dow firing on all
three coins on the same bar — simultaneous correlated entries,
so the 364 trades are materially fewer independent bets —
rather than temporal clustering within any single coin, where
spacing is more regular than Poisson. There are no dead
stretches pooled (max gap 4 days). Selection caveat stands:
Bonferroni p~0.75 (batch 62), forward paper remains the
arbiter, no sizing up.
