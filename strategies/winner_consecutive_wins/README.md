# winner_consecutive_wins (batch 74)

FAIL — longest pooled win streak 7 trades (gate >= 8), though
the top win-streak PnL $2,126.39 (a 4-trade streak) is 21.8%
of pooled net (gate <= 25%). 63 win streaks total, 30 of
length >= 3, 5 of length >= 5. Iid benchmark (seeded Monte
Carlo, 10,000 sims at 42.4% win rate): expected longest 6.43,
p95 9 — the observed 7 is unremarkable. Mirror image of batch
73's 17-trade losing streak: losses cluster far harder than
wins in this book.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_consecutive_wins/run_winner_consecutive_wins.py
python3 -m unittest discover -s strategies/winner_consecutive_wins -t .
```

Paper only, no network in tests or runner (local CSVs).
Diagnostic on the same pooled trades — never double-counted.
