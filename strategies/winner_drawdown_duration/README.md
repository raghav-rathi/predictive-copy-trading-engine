# winner_drawdown_duration (batch 70)

FAIL — shallow but chronic: max daily-realised drawdown only
-3.15% (-$2,057, peak 2026-05-10, trough 2026-06-02, recovered
2026-06-30) and longest underwater stretch 50d (gate <=60d),
but 219/281 days (77.9%) sit below the running peak (gate
<=50%). The book spends most of its life recovering.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_drawdown_duration/run_winner_drawdown_duration.py
python3 -m unittest discover -s strategies/winner_drawdown_duration -t .
```

Paper only, no network in tests or runner (local CSVs).
