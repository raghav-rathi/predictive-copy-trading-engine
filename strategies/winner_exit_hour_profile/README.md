# winner_exit_hour_profile (batch 78)

FAIL on both legs — exit hour 00Z alone nets $10,570.35,
114.4% of pooled net (gate <= 25%), and only 11/24 exit hours
are net-positive (gate >= 12). Entry-hour sensitivity: 00Z =
61.4% of net (batch 65: 79.3%), 10/24 positive. PnL timing is
dominated by the midnight-UTC exit mechanics.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_exit_hour_profile/run_winner_exit_hour_profile.py
python3 -m unittest discover -s strategies/winner_exit_hour_profile -t .
```

Paper only, no network in tests or runner (local CSVs).
