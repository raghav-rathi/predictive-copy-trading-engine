# dow_hammer_daily_correlation — backtest (batch 68)

Window t in [1773525600000, 1797516000000); bars BTC/ETH 6664,
HYPE 6662. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 16->17 extension closed 3 new dow trades for -$382.39
vs batch 67; re-run of registry winners, NOT new alpha.)

Haircut daily realised PnL: 158 union days; dow active 99,
hammer active 95, both active 36, neither 0 (every union day
has at least one book realising — by construction of the union).
Dow net $6,572.14, hammer net $3,601.24. Pearson +0.114,
Spearman -0.029 (all days); both-active Pearson +0.321,
Spearman +0.107, same-sign share 44.4% of 36 days. Daily sd:
dow $307.38, hammer $189.48, pooled $379.03; diversification
ratio 1.31. Taker: Pearson +0.115, both-active +0.323.

Verdict: **PASS** on the pre-registered gate. Honest read:
pooling genuinely cuts daily vol vs the sum of parts (ratio
1.31), but the mechanism is non-overlapping exit calendars
(only 36/158 days both realise), and conditional on overlap
the books correlate +0.32. Diversification yes, hedge no.
