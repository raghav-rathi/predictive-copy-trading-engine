# carry_entry_cost_amortization (batch 80)

PASS — entry cost amortises fast on a typical entry day,
but a tenth of entry days never break even at that day's
rate. Over 289 possible entry days (24h blocks), basket
breakeven hold at maker-haircut 9bp round trip: median
5.3d, p10 3.5d, p90 17.8d (taker 11bp: 6.4/4.3/21.7d;
maker-naive 3bp: 1.8/1.2/5.9d). Yet 10.4% of entry days
had non-positive daily net accrual after 2%/yr spot
drag, so 14.9% of entry days extrapolate to >30d and
11.4% to >90d/never. Realised cumulative breakeven is
kinder (median 5.8d, p90 14.0d, 1.4% censored): funding
mean-reversion rescues most poor entries if held. Per
coin at 9bp, median/p90: BTC 4.6/14.9d (19.4% nonpos),
ETH 4.3/15.9d (19.0%), HYPE 4.0/9.8d (8.0%) — but BTC's
realised p90 is 53.6d, the tail the extrapolation hides.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_entry_cost_amortization/run_carry_entry_cost_amortization.py
python3 -m unittest discover -s strategies/carry_entry_cost_amortization -t .
```

Paper only, no network in tests or runner (local CSVs).
