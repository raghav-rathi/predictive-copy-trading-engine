# carry_funding_level_regimes (batch 71)

FAIL — funding level persists only weakly at basket level:
Q5-Q1 forward-7d APR spread 1.87pp (gate >=2.0pp) and
Q5 (8.3%) does not beat Q3 (8.4%). BTC/ETH show persistence
(spreads 3.5/3.2pp); HYPE shows none (0.29pp).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_level_regimes/run_carry_funding_level_regimes.py
python3 -m unittest discover -s strategies/carry_funding_level_regimes -t .
```

Paper only, no network in tests or runner (local CSVs).
