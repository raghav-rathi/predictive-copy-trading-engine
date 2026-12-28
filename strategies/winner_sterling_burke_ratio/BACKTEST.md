# winner_sterling_burke_ratio — backtest (batch 79)

Window t in [1773525600000, 1798466400000); bars BTC/ETH 6928,
HYPE 6926. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4% (on the
$60k union equity). Taker (11bp RT): net $8,246.11, gross
$11,486.32, fees $3,240.21, PF 1.42, expectancy $22.41.
(Counted print is the dow+hammer re-run extended 1 day from
batch 78 — 368 vs 365 trades, net $8,863.40 vs $9,241.23; NOT
new alpha. This diagnostic is on the same trades and is not
double-counted.)

Haircut daily-equity ($10k base, 2026-03-19..2026-12-28, 285d =
0.780y): annualized return 1.136 (simple), 19 drawdown
episodes, max DD 13.49% ($2,057.28, peak 2026-05-10, trough
2026-06-02, recovered 2026-06-30). Second-largest episode is
the current unrecovered one: 9.54% ($1,990.20) from the
2026-12-13 peak to 2026-12-28 — its depth is still a lower
bound. Third: 7.25% (2026-09-15..2026-10-01). Sterling =
11.25 (denominator mean-top-3 DD 0.1009), Burke = 4.92
(denominator 0.2310), Calmar = 8.42 for reference. Taker
sensitivity: ann. return 1.057, 19 episodes, max DD 13.92%,
Sterling 10.08, Burke 4.41, Calmar 7.59.

Verdict: **PASS** the pre-registered gate (Sterling 11.25 and
Burke 4.92, both >= 1.0). Honest read: the ratios are enormous
because simple annualization of an 88.6% gain on the $10k
convention base over 0.78y dwarfs even a 13.5% max DD — and
that max DD is on the $10k base, not the -3.4% on the actual
$60k pooled capital. The book also ends the window mid-drawdown
(-9.54% unrecovered since Dec 13). In-sample selected book
that forward paper contradicts; diagnostic only, no sizing
implication.
