# winner_trade_duration (batch 73)

FAIL — pooled Pearson corr(hold hours, net PnL) +0.466
(gate |corr| <= 0.20), Spearman +0.627. Hold time strongly
tracks PnL in the dow+hammer book: trades held <=12h bleed
(168 trades, -$10,263 combined), trades held >12h carry the
book (193 trades, +$20,018). Median hold 14h, mean 15.9h,
p90 30h, max 109h (hammer). Much of this is exit-rule
mechanics — stops cut losers early, winners run to the time
exit — but per-trade expectancy cannot be read as
duration-free.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_trade_duration/run_winner_trade_duration.py
python3 -m unittest discover -s strategies/winner_trade_duration -t .
```

Paper only, no network in tests or runner (local CSVs).
