# carry_funding_ewma_forecast — backtest (batch 78)

Window t in [1773525600000, 1798380000000); 6904 aligned funding
hours, 6857 scored forecasts per series. Realized next-24h mean
basket funding averaged 8.412e-6/hr — well below the 1.25e-5
default, which is why the constant benchmark is biased high
(bias +4.088e-6) and worst by a wide margin.

Basket: EWMA MAE 2.578e-6, RMSE 3.492e-6, bias -2.25e-8;
naive trailing-24h MAE 2.652e-6, RMSE 3.618e-6, bias -8.1e-9;
constant 1.25e-5 MAE 4.901e-6, RMSE 6.373e-6. EWMA beats naive
by 2.8% on MAE and 3.5% on RMSE — a real but small edge.

Per-coin sensitivity (EWMA vs naive MAE): BTC 3.330e-6 vs
3.368e-6 (-1.1%), ETH 3.417e-6 vs 3.511e-6 (-2.7%), HYPE
4.126e-6 vs 4.551e-6 (-9.3%); EWMA also wins RMSE on all three
(BTC 4.552e-6 vs 4.774e-6, ETH 4.961e-6 vs 5.237e-6, HYPE
6.510e-6 vs 7.197e-6). Constant-default MAE per coin:
BTC 5.545e-6, ETH 5.611e-6, HYPE 4.468e-6 (HYPE's realized
mean 1.108e-5 sits closest to the default).

Verdict: **PASS** the pre-registered gate (basket EWMA MAE
2.578e-6 < naive 2.652e-6), consistently across coins. Honest
read: recency weighting helps a little, mostly on HYPE; the
improvement is small and the overlapping-target design gives
no significance claim. This supports using a smoothed/EWMA
rate in a carry gate over the raw rate or flat 24h mean, but
says nothing yet about gate profitability. No trades placed;
nothing to double-count.
