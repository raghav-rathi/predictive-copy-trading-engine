# dow_hammer_lead_lag (batch 69)

PASS — no lead-lag structure: max |lagged rho| 0.113 at lag +5 (gate <=0.30), contemporaneous +0.120. Neither book predicts the other at 1-5 day lags; pooling diversification is not undermined by a lagged shared factor.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/dow_hammer_lead_lag/run_dow_hammer_lead_lag.py
python3 -m unittest discover -s strategies/dow_hammer_lead_lag -t .
```

Paper only, no network in tests or runner (local CSVs).
