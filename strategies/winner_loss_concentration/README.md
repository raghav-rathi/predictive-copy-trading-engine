# winner_loss_concentration (batch 69)

PASS decisively — losses are diffuse churn, not disasters: worst-10 = 7.6% of gross losses (gate <=40%), 74 trades to half (gate >=15), worst trade -$141.86. Asymmetry vs batch 68 is the finding: win head concentrated, loss side capped by stops.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_loss_concentration/run_winner_loss_concentration.py
python3 -m unittest discover -s strategies/winner_loss_concentration -t .
```

Paper only, no network in tests or runner (local CSVs).
