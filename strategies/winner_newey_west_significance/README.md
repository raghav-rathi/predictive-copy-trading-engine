# winner_newey_west_significance (batch 72)

PASS — pooled HAC t +2.24 (gate >= 2.0, auto bandwidth L=5)
vs naive iid t +2.91. Batch 71 showed per-trade PnL is
serially correlated (lag1 +0.381), so iid standard errors
flatter the dow+hammer book; Newey-West (Bartlett kernel)
correction cuts the effective sample from 361 to ~215 but
pooled expectancy stays nominally significant. Dow alone
falls to HAC t +1.92; hammer rises (+1.61 -> +1.85, negative
autocorrelation). Daily-aggregated HAC t +2.18.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_newey_west_significance/run_winner_newey_west_significance.py
python3 -m unittest discover -s strategies/winner_newey_west_significance -t .
```

Paper only, no network in tests or runner (local CSVs).
