# winner_gini_concentration (batch 74)

PASS — pooled haircut win-Gini 0.458 (gate <= 0.65) and
effective number of wins 82.4 of 153 winning trades (gate
>= 40). Gross wins $28,082.73 are moderately spread: the top
decile of wins (16 trades) holds 32.3% of gross wins, and
losses are far more equal still (loss-Gini 0.237, effective
losses 175.3 of 208). Per underlying: dow win-Gini 0.438 /
effective wins 61.3; hammer 0.491 / 23.6 (hammer alone would
miss the effective-wins bar — it has only 50 wins).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_gini_concentration/run_winner_gini_concentration.py
python3 -m unittest discover -s strategies/winner_gini_concentration -t .
```

Paper only, no network in tests or runner (local CSVs).
