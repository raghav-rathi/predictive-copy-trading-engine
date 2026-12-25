# winner_trade_spacing (batch 76)

FAIL — pooled entry-gap CV 1.379 (gate <= 1.20), burstiness
B = 0.159, median gap 1.0h vs mean 18.5h, 48.5% of gaps <1h,
none >7d (max 96h). The burstiness is mechanical cross-coin
synchronisation, not per-instrument clustering: dow enters all
3 coins on the same bar (median gap 0h, CV 1.448), hammer CV
0.919, and per-coin CVs are 0.50-0.58 (very regular).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_trade_spacing/run_winner_trade_spacing.py
python3 -m unittest discover -s strategies/winner_trade_spacing -t .
```

Paper only, no network in tests or runner (local CSVs).
