# winner_pnl_autocorrelation — backtest (batch 71)

Window t in [1773525600000, 1797775200000); bars BTC/ETH 6736,
HYPE 6734. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(Dec 19->20 extension closed no new trades — identical print
to batch 70, re-run of registry winners, NOT new alpha.)

Haircut autocorrelation (exit-time order, per-trade net PnL):
pooled lag1 rho +0.381 (p<0.001), lag2 +0.133 (p=0.012),
lag3 -0.036, lag5 -0.123 (p=0.020), lag10 +0.043. Sign runs
126 vs 176.2 expected under independence (z=-5.43, p<0.001) —
wins and losses cluster hard. Split: dow lag1 +0.438
(p<0.001), runs 76 vs 117.5 (z=-5.49); hammer is clean at
every lag (max |rho| 0.117, runs 59 vs 59.7, p=0.90). Taker
near-identical (pooled lag1 +0.380).

Verdict: **FAIL** the pre-registered gate (max |rho| 0.381 >
0.15), driven entirely by dow. Honest read: this is mostly
mechanical, not a free streak overlay — dow fires the same
weekday signal across 3 coins that exit adjacently, so
neighbours share regime and often sign; exit-order adjacency
overstates tradable predictability (the "previous" trade may
still be open when the next is entered). What it does kill is
any iid assumption for dow: effective sample size is well
below 237, standard errors / t-stats on dow expectancy are
overstated, and drawdowns will cluster. Hammer shows no such
effect. Do not build a streak sizer on this without a
calendar-time, entry-known-at-entry test.
