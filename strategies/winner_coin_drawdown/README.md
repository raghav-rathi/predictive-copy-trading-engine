# winner_coin_drawdown (batch 71)

FAIL — BTC maxDD $1,480.88 is 0.84x its $1,766.57 net (gate
<=0.50x), 217 days longest underwater, May peak still
unrecovered. ETH (0.15x, recovery 6.50, 61% of pooled net) and
HYPE (0.31x) pass; pooled 0.20x hides the BTC path risk.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_coin_drawdown/run_winner_coin_drawdown.py
python3 -m unittest discover -s strategies/winner_coin_drawdown -t .
```

Paper only, no network in tests or runner (local CSVs).
