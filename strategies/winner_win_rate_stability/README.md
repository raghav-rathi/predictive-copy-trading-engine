# winner_win_rate_stability (batch 71)

FAIL, narrowly — min rolling 60-trade win rate 31.7% vs
breakeven 32.3% (payoff 2.09, overall win 42.7%). Only 1 of 30
overlapping windows below breakeven; all four chronological
quarters net-positive (win 40-47%); ETH 49.2% carries it, BTC
38.8% lags. The book has still lived through a losing
60-trade stretch (-$657).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_win_rate_stability/run_winner_win_rate_stability.py
python3 -m unittest discover -s strategies/winner_win_rate_stability -t .
```

Paper only, no network in tests or runner (local CSVs).
