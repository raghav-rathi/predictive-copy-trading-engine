# winner_var_es — backtest (batch 73)

Window t in [1773525600000, 1797948000000); bars BTC/ETH 6784,
HYPE 6782. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 72 — no new
closes in the extra day, print identical; NOT new alpha.)

Historical VaR/ES, loss-positive (positive = dollar loss),
haircut. Per trade, pooled (n=361): VaR95 $127.15, ES95
$133.10 (19 tail obs), VaR99 $135.01, ES99 $138.79; worst
trade -$141.86. Dow (n=240): ES95 $133.50, ES99 $139.36.
Hammer (n=121): ES95 $131.51, ES99 $135.72. The per-trade
tail is compressed against the stop distance — ES barely
exceeds VaR at either level.

Daily-aggregated (UTC exit day, zero days included, 278
days, mean +$35.09/day, worst day -$487.23, best +$2,126.39):
VaR95 $334.22, ES95 $375.38, VaR99 $384.70, ES99 $432.89
(3 tail days). Dow/day VaR99 $369.57; hammer/day (274 days)
VaR99 $234.07, ES99 $243.35. Taker: per-trade ES95 $134.33,
daily VaR99 $390.86 — same conclusion.

Verdict: **PASS** the pre-registered gate (ES95 $133.10 <=
$300 and daily VaR99 $384.70 <= $600), with wide margins.
Honest read: at current sizing the book's historical tail is
small vs a $60k book — worst day ever was -0.8% of it. But
this is in-sample, stop-capped, and the 99% figures rest on
a handful of observations; a regime break or gap through
stops is not in this distribution. Selection caveat stands:
Bonferroni p~0.75 (batch 62); forward paper remains the
arbiter. No sizing up on a tail estimate this thin.
