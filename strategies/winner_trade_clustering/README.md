# winner_trade_clustering (batch 72)

PASS — the pooled dow+hammer book is not a few burst days:
the top decile of active days by trade count (16 days, 19.7%
of trades) contributed 36.3% of net PnL (gate <50%). Median
inter-exit gap 7.5h, 34% of exits within 1h of the previous
one (dow's 3-coin same-signal mechanic), burstiness +0.052.
Hammer alone is sparse (median gap 38h); dow exits in triples.

Motivation: batches 62-71 audited concentration by trade,
coin, weekday and hour, and serial dependence; this checks
the calendar axis — whether PnL arrived in bursts that would
concentrate margin/attention demands and make the print a
handful of busy days.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_trade_clustering/run_winner_trade_clustering.py
python3 -m unittest discover -s strategies/winner_trade_clustering -t .
```

Paper only, no network in tests or runner (local CSVs).
