# winner_risk_adjusted_daily — backtest (batch 69)

Window t in [1773525600000, 1797602400000); bars BTC/ETH 6688,
HYPE 6686. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 17->18 extension closed no new winner trades; identical
counted print to batch 68 — re-run of registry winners, NOT new
alpha.)

Haircut daily (274 calendar days, 158 active): mean
$37.13/day, std $289.20, best +$2,126.39, worst -$487.23.
Sortino 6.03, Calmar 7.16, annualised return 22.6% on $60k,
daily-path maxDD 3.15%, Ulcer 1.11. Taker Sortino 5.60,
Calmar 6.56.

Verdict: **PASS** — and near-vacuous, like batch 68's slippage
proxy. Zero-filled idle days (116/274) and realised-exit
bucketing mechanically inflate downside ratios; a Sortino of
6 is a construction artifact, not a risk claim. The honest
content: worst realised day -$487 on $60k, best +$2,126 —
the daily distribution is right-skewed, consistent with
payoff asymmetry. Do not cite Sortino/Calmar externally.
