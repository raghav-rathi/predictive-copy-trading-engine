# winner_tail_dependence_coins — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, win 42.0%, Sharpe 2.40, maxDD -3.4%.
Taker (11bp RT): net $8,760.91, PF 1.46. (Counted print is the
dow+hammer re-run extended 1 day from batch 75 — 1 new close
lost -$118.32; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Daily PnL by coin (UTC exit date, zero-filled, 287 days),
haircut: BTC net $1,525.94, 105 active days, decile threshold
-$109.53, 29 worst days (10.1%); ETH net $5,929.81, 112 active,
threshold -$107.12, 29 worst; HYPE net $1,921.48, 106 active,
threshold -$106.30, 29 worst. Joint worst-decile days vs
independence expectation 2.87 days (0.01): BTC-ETH 16 days,
rate 0.0557, ratio 5.57x (conditional 55.2% either way);
ETH-HYPE 13 days, 0.0453, 4.53x (44.8%); BTC-HYPE 10 days,
0.0348, 3.48x (34.5%). Ratios vs the empirical marginal
product (0.0102) are nearly identical (5.46x / 4.44x / 3.41x).
Taker sensitivity: identical joint counts and verdict.

Verdict: **FAIL** the pre-registered gate (max joint rate
<=0.02; actual 0.0557). Honest read: this is the expected
signature of the book's construction — dow trades fire on the
same weekdays across coins, so exits and losses land on the
same days — but the size matters: given a BTC worst-decile
day, ETH is also worst-decile 55% of the time, not 10%. The
three coins are closer to one correlated bet in the tail than
three diversifying ones; position sizing should treat them
that way. Small counts (~287 days) widen noise but cannot
explain a 3.5-5.6x excess on every pair. Selection caveat
stands: Bonferroni p~0.75 (batch 62), forward paper remains
the arbiter, no sizing up.
