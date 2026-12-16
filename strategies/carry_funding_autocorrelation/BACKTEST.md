# carry_funding_autocorrelation — backtest (batch 67)

Funding window t in [1773525600000, 1797429600000),
2026-03-14T22:00Z to 2026-12-16T14:00Z exclusive, 6,640h
(6,640/6,640 hours present per coin). Measurement only —
no trades, no costs, no PnL. Mean funding APR is gross on
notional, before the carry units' 11bp maker round trip
and spot drag.

## Per coin

| Coin | Mean funding APR | Positive share | lag 1h | lag 6h | lag 24h | lag 72h | lag 168h | Sign persistence 24h | Negative persistence 24h |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 6.12% | 81.8% | 0.836 | 0.565 | 0.401 | 0.250 | 0.113 | 0.868 (n=5,416) | 0.403 (n=1,200) |
| ETH | 6.10% | 82.4% | 0.853 | 0.570 | 0.386 | 0.251 | 0.085 | 0.869 (n=5,447) | 0.392 (n=1,169) |
| HYPE | 9.70% | 90.1% | 0.614 | 0.239 | 0.151 | 0.087 | -0.015 | 0.906 (n=5,960) | 0.146 (n=656) |

## Gate

Pre-registered: lag-24 autocorrelation > 0.3 for at least
2 of 3 coins AND 24h sign persistence > 0.6 for at least
2 of 3. **PASS**: autocorrelation clears on BTC (0.401)
and ETH (0.386), fails on HYPE (0.151); sign persistence
clears on all three (0.868 / 0.869 / 0.906).

Honest reading: the majors' funding really is persistent a
day out — entering carry on observed positive BTC/ETH
funding is entering a regime, not a coin flip, and negative
funding spells are comparatively short (negative
persistence 0.39-0.40, i.e. most negative hours flip back
within a day). HYPE is the opposite profile: highest mean
APR (9.70%) and highest sign persistence (0.906, mostly
because funding is positive 90% of hours — compare against
that base rate, not 0.5), but the weakest magnitude
autocorrelation (0.151 at 24h, ~0 by a week): HYPE pays
more and predicts less. Persistence also decays fast —
by 168h even BTC is 0.113 — so this supports day-scale
entry/hold decisions, not week-scale funding forecasts.
Persistence is not profitability: at 5% spot drag the
majors' carry net APR is ~1% (carry_coin_concentration),
however predictable the gross stream is.
