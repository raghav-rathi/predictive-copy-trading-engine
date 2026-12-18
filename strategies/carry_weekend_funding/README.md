# carry_weekend_funding (batch 69)

PASS — weekends pay nearly weekday rates: basket weekend APR 6.94% vs weekday 7.47% (ratio 0.93, gate >=0.5). No dead-weekend discount; 7-day carry holds earn a 7-day rate.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_weekend_funding/run_carry_weekend_funding.py
python3 -m unittest discover -s strategies/carry_weekend_funding -t .
```

Paper only, no network in tests or runner (local CSVs).
