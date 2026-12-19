# winner_capital_efficiency — backtest (batch 70)

Window t in [1773525600000, 1797688800000); bars BTC/ETH 6712,
HYPE 6710. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(The Dec 18->19 extension closed one new hammer trade, -$59.90
vs batch 69's print — re-run of registry winners, NOT new alpha.)

Haircut capital: traded notional $5,787,979 (entry $2,893,539 +
exit $2,894,441; fees-implied cross-check ratio 1.000), mean
entry notional $8,083. Turnover 96.47x the $60k book (entry-
only 48.23x; ~126x/yr traded annualised). Net 17.47bp per $
traded (gross 21.97bp, fees 4.50bp per traded leg = 9bp RT;
fees eat 20.5% of gross). Entry-leg basis: 34.95bp. Per
underlying: dow 17.37bp on $3.78M traded, hammer 17.66bp on
$2.00M — near-identical efficiency, no free rider. Taker:
16.49bp, 95.98x — also passes.

Deployment: sum holds 5,741h (mean 16.0h, median 14h); net
$42.28 per position-day deployed, $81.40 per union-deployed
day (2,982 union hours), $36.16 per calendar day. Mean
concurrent notional $6,393 (10.7% of book; $14,390 while
deployed), max $67,552, mean 0.86 / max 5 concurrent positions.
Return on book capital 16.86% over ~280 days.

Verdict: **PASS** both legs, neither comfortably (17.47 vs
15bp; 96.5 vs 100x). Honest read: this is a churn book — $5.8M
of trading to extract $10.1k, and the bp margin over the gate
is thinner than the 9bp RT cost itself, so a modest cost-model
miss erases the pass. The offsetting fact is idle capital:
only ~11% of the $60k is at work on average, so the constraint
is edge-per-trade, not capital. Do not size up on this.
