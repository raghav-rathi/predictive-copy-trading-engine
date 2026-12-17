# carry_breakeven_drag — backtest (batch 68)

Window t in [1773525600000, 1797516000000), 6664 funding hours
per coin, $10k notional/coin, 11bp maker round trip once.

Per coin (gross APR / zero-breakeven drag / drag-at-4.5% /
net APR @2% drag / @5% drag / negative-funding share):
BTC 6.13% / 5.99% / 1.49% / 3.99% / 0.99% / 18.1%;
ETH 6.12% / 5.97% / 1.47% / 3.97% / 0.97% / 17.6%;
HYPE 9.70% / 9.55% / 5.05% / 7.55% / 4.55% / 9.9%.
Basket: gross 7.32%, zero-breakeven drag 7.17%, drag-at-4.5%
2.67%, net @2% 5.17% (matches batch 66's 5.16-5.18%), @5% 2.17%.

Verdict: **PASS** both legs. Honest read: the deployment gate
survives the standard 2% drag only as a HYPE-inclusive basket;
a BTC/ETH-only carry book is a ~4% APR-on-notional (~2% on
total capital) product before basis risk. Carry remains a
modest structural yield, not an edge — and batch 67's leverage
cap (~1x HYPE) still binds.
