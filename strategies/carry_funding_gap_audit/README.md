# carry_funding_gap_audit (batch 77)

FAIL on the stale clause, perfect on structure. Over
6,880 expected hours/coin: 0 missing, 0 duplicates,
0 misaligned, 0 zero-rate, 0 extremes on BTC/ETH/HYPE —
the cache every carry result rests on is complete. But
identical consecutive rates are rampant (3,017–4,469
repeat pairs/coin; longest run ETH 336h), all pinned at
exactly 1.25e-05/hr, Hyperliquid's default funding rate.
Read: not a frozen feed — default-rate pinning is real
income, but hourly prints are far from independent.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_gap_audit/run_carry_funding_gap_audit.py
python3 -m unittest discover -s strategies/carry_funding_gap_audit -t .
```

Paper only, no network in tests or runner (local CSVs).
