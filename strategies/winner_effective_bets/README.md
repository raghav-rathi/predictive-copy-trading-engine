# winner_effective_bets (batch 78)

FAIL — 169 clusters / 365 trades = 46.3% < 50% gate at 6h
single-linkage entry clustering. Effective bets = 80.1 by
absolute cluster-net shares; largest cluster net $1,573.28
(17.0% of pooled net). The 365 trades are ~80-169 bets, not
365 independent ones.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_effective_bets/run_winner_effective_bets.py
python3 -m unittest discover -s strategies/winner_effective_bets -t .
```

Paper only, no network in tests or runner (local CSVs).
