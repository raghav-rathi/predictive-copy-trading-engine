# carry_funding_rank_stability (batch 75)

FAIL — top-coin persistence 0.526 (gate >= 0.55) despite mean
Kendall tau 0.240 (gate >= 0.20), 270 observations. HYPE is
the trailing-7d leader 64.1% of days (ETH 24.4%, BTC 11.5%),
yet even so the leader flips next day ~47% of the time.
Rotation toward last week's leader is chasing a coin flip.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_rank_stability/run_carry_funding_rank_stability.py
python3 -m unittest discover -s strategies/carry_funding_rank_stability -t .
```

Paper only, no network in tests or runner (local CSVs).
