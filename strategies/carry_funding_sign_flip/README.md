# carry_funding_sign_flip (batch 69)

FAIL — funding sign flips ~2.3x/day and the pooled median positive run is only 4h (gate >=12h), despite 84.8% of hours paying. The positive share is carried by rare long runs (max 468-536h), not typical persistence.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_sign_flip/run_carry_funding_sign_flip.py
python3 -m unittest discover -s strategies/carry_funding_sign_flip -t .
```

Paper only, no network in tests or runner (local CSVs).
