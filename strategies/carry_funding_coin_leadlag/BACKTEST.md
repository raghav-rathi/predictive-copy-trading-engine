# carry_funding_coin_leadlag — backtest (batch 71)

Hourly funding changes, lags -24..+24h, ~6.7k change obs
per pair. BTC->ETH: contemporaneous rho 0.219, best lagged
0.026 @+13h, max |lagged| 0.055 (at -1h, rho -0.044).
BTC->HYPE: rho0 0.047, best lagged 0.023 @+20h.
ETH->HYPE: rho0 -0.006, best lagged 0.056 @+4h — the
largest of 147 lagged correlations and still noise-scale
(gate 0.20). Near lags are ~0 or slightly negative
(BTC->ETH +1h -0.039), consistent with common shocks
hitting both coins in the same hour plus mean-reverting
funding prints.

Verdict: **FAIL**, decisively. There is no hours-ahead
funding lead to rotate carry on; even the contemporaneous
link is weak outside BTC-ETH, and HYPE funding moves
essentially independently. Rotation timing must come from
levels/persistence (batch-71 level regimes: weak) not
cross-coin leads. Caveats: linear correlation of changes
only; rotation costs/spot churn not modelled (moot at
rho~0.05); one regime, in-sample.
