# winner_fee_share (batch 69)

PASS — fees are 8.9% of gross wins (gate <=20%), fee multiple to erase net 4.91x (gate >=3x), net retention 79.6% of gross. Unlike the dead 1h TA program, this book's gross edge is ~5x its fee bill at haircut costs.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_fee_share/run_winner_fee_share.py
python3 -m unittest discover -s strategies/winner_fee_share -t .
```

Paper only, no network in tests or runner (local CSVs).
