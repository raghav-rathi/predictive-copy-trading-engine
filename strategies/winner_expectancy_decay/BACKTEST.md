# winner_expectancy_decay — backtest (batch 69)

Window t in [1773525600000, 1797602400000); bars BTC/ETH 6688,
HYPE 6686. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 17->18 extension closed no new winner trades; identical
counted print to batch 68 — re-run of registry winners, NOT new
alpha.)

Haircut blocks (119 trades each, exit-time order): block1
net $4,983.48 exp $41.88 win 46.2% PF 1.98; block2 $2,587.90
exp $21.75 PF 1.39; block3 $2,601.99 exp $21.87 PF 1.42.
Last/first = 0.522. OLS slope -$7.72 per 100 trades, t=-0.85.
Taker: last/first 0.495, still passes.

Verdict: **PASS**. Expectancy halved from the first third but
the decay has plateaued — blocks 2 and 3 are indistinguishable,
and the slope is not statistically distinguishable from flat
at this n. The forward OOS book (-$363, n=9) remains the
contrary evidence; in-sample plateau does not overrule it.
