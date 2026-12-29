# winner_consecutive_loss_recovery (batch 80)

FAIL — median recovery of the 14 losing streaks >= 5 is 14
trades (gate <= 30), but the book ends inside a 17-trade losing
streak (Dec 14–28, depth $1,990.20) that is unrecovered at
window end, which the gate forbids. In-sample selected book;
diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_consecutive_loss_recovery/run_winner_consecutive_loss_recovery.py
python3 -m unittest discover -s strategies/winner_consecutive_loss_recovery -t .
```

Paper only, no network in tests or runner (local CSVs).
