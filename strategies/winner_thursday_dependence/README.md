# winner_thursday_dependence (batch 76)

FAIL — Thursday entries are 92.3% of dow net (gate <= 60%):
dow trades only Mon (120 trades, +$450.82, exp $3.76, PF 1.07)
and Thu (123 trades, +$5,385.07, exp $43.78, PF 1.96) by
construction, and Thursday carries essentially all of it.
Leave-Thursday-out pooled book still makes +$3,734.86
(226 trades, exp $16.53, PF 1.30) — hammer plus the thin dow
Monday leg — so the pooled book survives without Thursday,
but dow itself is a Thursday trade with a Monday appendage.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_thursday_dependence/run_winner_thursday_dependence.py
python3 -m unittest discover -s strategies/winner_thursday_dependence -t .
```

Paper only, no network in tests or runner (local CSVs).
