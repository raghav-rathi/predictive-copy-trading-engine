# winner_tail_dependence_coins (batch 76)

FAIL — worst-decile days coincide far beyond independence:
BTC-ETH joint rate 0.0557 (16/287 days, 5.57x the 0.01
independence expectation; gate <=0.02), ETH-HYPE 0.0453
(4.53x), BTC-HYPE 0.0348 (3.48x). The coins' bad days cluster;
cross-coin diversification is weakest in the tail.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_tail_dependence_coins/run_winner_tail_dependence_coins.py
python3 -m unittest discover -s strategies/winner_tail_dependence_coins -t .
```

Paper only, no network in tests or runner (local CSVs).
