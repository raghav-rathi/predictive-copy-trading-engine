# winner_forward_power (batch 76)

FAIL — P(recover to cum > 0 by n=30 | -$1,077.55 at n=15)
= 0.150 under the in-sample bootstrap (gate >= 0.20); by n=20
only 0.022, by n=50 0.413. Required average to break even:
$215.51/trade by n=20, $71.84 by n=30 vs in-sample expectancy
$25.76. Even if in-sample expectancy were true, recovery by
n=30 is a ~1-in-7 shot; the n=20 falsification threshold is
nearly unreachable (2.2%).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_forward_power/run_winner_forward_power.py
python3 -m unittest discover -s strategies/winner_forward_power -t .
```

Paper only, no network in tests or runner (local CSVs).
