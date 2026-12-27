# carry_funding_ewma_forecast (batch 78)

PASS — causal EWMA (halflife 24h) forecasts next-24h mean
basket funding with MAE 2.578e-6 vs naive trailing-24h mean
2.652e-6 (-2.8%; RMSE -3.5%), winning on all three coins
(HYPE most, -9.3% MAE). Constant default rate 1.25e-5 is far
worse (MAE 4.901e-6, biased high: realized basket mean was
8.412e-6/hr). Small, consistent edge for a smoothed carry gate;
not a profitability claim.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_ewma_forecast/run_carry_funding_ewma_forecast.py
python3 -m unittest discover -s strategies/carry_funding_ewma_forecast -t .
```

Paper only, no network in tests or runner (local CSVs).
