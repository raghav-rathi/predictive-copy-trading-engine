# winner_gain_to_pain_ratio (batch 79)

PASS — monthly gain-to-pain 12.17 (10 months, 3 losing summing
-$728.52 vs +$8,863.40 net, haircut). But the daily ratio is
only 0.545 (94 losing days, -$16,262.42): monthly netting hides
the pain. In-sample selected book; diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_gain_to_pain_ratio/run_winner_gain_to_pain_ratio.py
python3 -m unittest discover -s strategies/winner_gain_to_pain_ratio -t .
```

Paper only, no network in tests or runner (local CSVs).
