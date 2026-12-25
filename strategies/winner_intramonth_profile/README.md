# winner_intramonth_profile (batch 76)

PASS — max week-of-month share of pooled net 39.4% (days 1-7;
gate <= 50%) and 4 of 5 weeks net-positive (gate >= 3). But the
book is front-loaded: days 1-10 alone are 56.2% of net and the
first two weeks 77.7% combined, while days 15-21 are slightly
negative (-$128.78). Terciles: 1-10 $5,272.32 / 11-20
$2,947.69 / 21-31 $1,157.22.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_intramonth_profile/run_winner_intramonth_profile.py
python3 -m unittest discover -s strategies/winner_intramonth_profile -t .
```

Paper only, no network in tests or runner (local CSVs).
