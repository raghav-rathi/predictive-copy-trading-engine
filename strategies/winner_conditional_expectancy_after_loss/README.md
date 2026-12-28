# winner_conditional_expectancy_after_loss (batch 79)

FAIL — after-loss expectancy is -$24.29 (n=214, win 29.0%)
vs +$91.50 after a win (n=153, win 58.8%); diff -$115.80,
Welch t=-6.11 p=4.0e-9, permutation p=5.0e-5 (20000 draws,
seed 20261228). After two losses -$29.28 (n=151), after
worst-decile prev -$37.67 (n=37). Losses cluster hard in the
pooled exit-order sequence — but that sequence mixes six
overlapping books, so this is serial dependence (same-exit
correlated closes), not proof a per-book stand-aside overlay
works. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_conditional_expectancy_after_loss/run_winner_conditional_expectancy_after_loss.py
python3 -m unittest discover -s strategies/winner_conditional_expectancy_after_loss -t .
```

Paper only, no network in tests or runner (local CSVs).
