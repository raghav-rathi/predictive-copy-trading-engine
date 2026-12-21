# winner_trade_clustering — backtest (batch 72)

Window t in [1773525600000, 1797861600000); bars BTC/ETH 6760,
HYPE 6758. Pooled haircut: 361 trades, net $9,755.16, gross
$12,375.81, fees $2,620.65, PF 1.53, expectancy $27.02, win
42.4%, Sharpe 2.51, maxDD -3.4%. Taker: net $9,138.02, PF 1.49.
(Counted print is the same pooled dow+hammer book re-run
extended 1 day vs batch 71 — 3 new dow closes lost -$358.33,
hammer unchanged — NOT new alpha.)

Haircut clustering (exit-time order): pooled median inter-exit
gap 7.5h, p90 60.1h, mean 18.4h; 34% of gaps <=1h, 48% <=6h,
73% <=24h. Active 160 of 278 calendar days; trades/active day
mean 2.26, median 2, p90 4, max 6 (histogram: 60x1, 31x2,
44x3, 19x4, 5x5, 1x6). Burstiness B = +0.052 over calendar
days (-0.306 active-only) — near Poisson-like overall. Top
decile = 16 busiest days (>=4 trades, 71 trades = 19.7% of
trades) contributed $3,537.53 = 36.3% of net (taker 37.3%).

Split: dow median gap 5.0h, 41% within 1h, 100 active days,
mean 2.40/max 3 trades/day (60 of 100 days exactly 3 — the
3-coin same-signal mechanic), B = +0.182, top-decile share
38.9% (but all 60 three-trade days tie, so the earliest-10
tie-break makes this share partly arbitrary). Hammer is far
sparser: median gap 38.0h, 11% within 1h, 96 active days,
mean 1.26/max 4, B = +0.214, top-decile share 40.2%.

Verdict: **PASS** the pre-registered gate (36.3% < 50%). The
book is not a few burst days: the busiest tenth of days holds
about a fifth of trades and just over a third of net, roughly
proportional. Honest caveats: exits still cluster within days
(a third within an hour of the previous exit, dow-driven),
active-day PnL concentration was already known to be high
(top-10 trades = 63% of net, batch 68), and tie-breaking
among equal-count days moves the dow/pooled shares somewhat.
Temporal spread does not rescue the selection caveat.
