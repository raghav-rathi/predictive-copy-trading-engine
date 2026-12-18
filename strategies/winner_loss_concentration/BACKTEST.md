# winner_loss_concentration — backtest (batch 69)

Window t in [1773525600000, 1797602400000); bars BTC/ETH 6688,
HYPE 6686. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 17->18 extension closed no new winner trades; identical
counted print to batch 68 — re-run of registry winners, NOT new
alpha.)

Haircut: gross losses $17,909.36 over 204 losers; worst-1
0.8%, worst-5 3.8%, worst-10 7.6% ($1,352.53), worst-20 14.7%,
worst-50 34.9% of gross losses. 74 worst-first trades to half,
204 to full. Gini(losses) 0.238, effective losses 171.7/204.
Worst single trade -$141.86. Taker near-identical (worst-10
7.5%, to-half 74).

Verdict: **PASS** both legs by wide margins. Honest read: the
mirror image of batch 68 — wins are head-concentrated (top-10
63% of net) while losses are diffuse (worst-10 7.6% of gross
losses). Stops are doing their one job: no disaster tail to
filter. Any improvement must come from the win side, which
batch 66 showed take-profits destroy.
