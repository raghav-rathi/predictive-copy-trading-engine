# winner_expectancy_decay (batch 69)

PASS — last-third expectancy $21.87 is 52% of first-third $41.88 (gate >=40%) and positive; decay is real but plateaued: blocks 2 and 3 are flat ($21.75 -> $21.87), slope -$7.72/100 trades (t=-0.85, not significant).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_expectancy_decay/run_winner_expectancy_decay.py
python3 -m unittest discover -s strategies/winner_expectancy_decay -t .
```

Paper only, no network in tests or runner (local CSVs).
