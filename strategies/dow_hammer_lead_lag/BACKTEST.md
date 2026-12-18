# dow_hammer_lead_lag — backtest (batch 69)

Window t in [1773525600000, 1797602400000); bars BTC/ETH 6688,
HYPE 6686. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 17->18 extension closed no new winner trades; identical
counted print to batch 68 — re-run of registry winners, NOT new
alpha.)

Haircut daily rhos (274 days, dow active 99, hammer 95):
lag-5 -0.051, -4 +0.040, -3 +0.001, -2 +0.047, -1 -0.077,
0 +0.120, +1 +0.014, +2 +0.049, +3 +0.054, +4 -0.057,
+5 -0.113. Max |lagged| 0.113. Taker near-identical.

Verdict: **PASS**. No lag in -5..+5 days approaches the 0.30
gate; the largest (lag+5, -0.113) is within multiple-
comparison noise for 10 lags. Combined with batch 68
(contemporaneous +0.114, both-active +0.32): the books share
a mild same-day regime factor and nothing at a lag. No
lead-lag filter or timing overlay is justified.
