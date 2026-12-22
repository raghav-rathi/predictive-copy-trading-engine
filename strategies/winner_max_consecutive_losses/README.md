# winner_max_consecutive_losses (batch 73)

FAIL — longest pooled losing streak 17 trades (gate <= 10),
worst streak drawdown $1,700.28 (gate <= $1,500), 14 losing
streaks of 5+ in 361 trades. Recovery to the pre-streak
equity peak after the worst streak took 45 trades / 39.3
days. Context: longest winning streak 7 trades (+$1,777.98).
Dow alone streaked 15 (-$1,355.16); hammer's worst streak
(7, -$599.91) never recovered to its pre-streak peak within
the window. Exit order; zero PnL counts as non-loss (no zero
trades occurred).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_max_consecutive_losses/run_winner_max_consecutive_losses.py
python3 -m unittest discover -s strategies/winner_max_consecutive_losses -t .
```

Paper only, no network in tests or runner (local CSVs).
