# winner_sterling_burke_ratio (batch 79)

PASS — Sterling 11.25, Burke 4.92 (Calmar 8.42), haircut.
Daily equity on a $10k base: ann. return 1.136 over 285d, 19
drawdown episodes, max DD 13.49%; the book ends mid-drawdown
(-9.54% unrecovered since 2026-12-13). In-sample selected
book; diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_sterling_burke_ratio/run_winner_sterling_burke_ratio.py
python3 -m unittest discover -s strategies/winner_sterling_burke_ratio -t .
```

Paper only, no network in tests or runner (local CSVs).
