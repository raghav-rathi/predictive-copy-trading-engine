# winner_ruin_probability (batch 77)

PASS — bootstrap ruin probability at a $5,000 bankroll over
500 trades = 0.0000 (0 of 20,000 paths; gate < 0.05) at fixed
~$10k notional/trade. At $2,000 bankroll ruin is 0.0154;
median max drawdown along paths $1,632.58, q95 $2,789.20;
P(cum > 0 at 500 trades) 0.9999. Caveat: iid bootstrap ignores
loss clustering/autocorrelation from earlier batches, so ruin
is understated, and it assumes the in-sample winner
distribution is true — forward paper says otherwise so far.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_ruin_probability/run_winner_ruin_probability.py
python3 -m unittest discover -s strategies/winner_ruin_probability -t .
```

Paper only, no network in tests or runner (local CSVs).
