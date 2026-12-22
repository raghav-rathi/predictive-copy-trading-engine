# winner_heteroskedasticity (batch 73)

PASS — monthly variance ratio 3.37 (gate <= 4.0; max 2026-08 /
min 2026-03, months n>=15) and Brown-Forsythe p=0.91
(gate >= 0.01). Per-trade net PnL variance of the pooled
dow+hammer book is not materially unstable across months:
monthly std ranges $126.61–$232.55 with no significant
dispersion difference (Levene p=0.60). By coin ratio 1.78,
by underlying 1.50. Batch 72's single-LRV HAC reading is not
undermined by month-level heteroskedasticity.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_heteroskedasticity/run_winner_heteroskedasticity.py
python3 -m unittest discover -s strategies/winner_heteroskedasticity -t .
```

Paper only, no network in tests or runner (local CSVs).
