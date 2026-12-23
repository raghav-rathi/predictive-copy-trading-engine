# carry_funding_acf_decay — backtest (batch 74)

Window t in [1773525600000, 1798034400000), 6,808 aligned
hours. Always-on short perp + long spot, $10k/coin; basket
APR 7.34%, net +$1,712 on $30k. ACF = Pearson corr of lagged
pairs; half-life interpolated between sampled lags (lag 0
anchored at 1.0).

Basket ACF: 1h 0.760, 6h 0.495, 12h 0.418, 24h 0.375,
48h 0.298, 72h 0.254, 168h 0.094; half-life 5.9h.
BTC: 0.833 / 0.560 / 0.444 / 0.395 / 0.281 / 0.245 / 0.111,
half-life 9.1h, APR 6.18%. ETH: 0.851 / 0.569 / 0.423 /
0.385 / 0.312 / 0.251 / 0.081, half-life 8.8h, APR 6.16%.
HYPE: 0.607 / 0.237 / 0.177 / 0.150 / 0.107 / 0.086 / -0.015,
half-life 2.4h, APR 9.69%.

Verdict: **FAIL** — basket lag-24 ACF 0.375 clears its 0.30
leg, but half-life 5.9h misses the >= 12h leg by 2x. The
shape matters more than the verdict: decay is two-speed — a
fast drop through 0.5 within ~6h, then a persistent tail
still at 0.25 by 72h. That tail is likely slow regime drift
within one window, not tradeable short-horizon persistence;
HYPE (best APR) is the least persistent stream. Funding-
income only; spot leg/basis/fees/margin not modelled; one
regime, in-sample.
