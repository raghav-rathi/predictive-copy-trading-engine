# winner_fee_tier_sensitivity (batch 76)

PASS — pooled net at 15bp RT is +$7,619.88 (exp $20.93,
PF 1.39), well above the >$0 gate. Full sweep from the 9bp
haircut base: 3bp +$11,134.58 / PF 1.63; 9bp +$9,377.23 /
1.50; 11bp +$8,791.45 / 1.46; 15bp +$7,619.88 / 1.39;
20bp +$6,155.42 / 1.30; 30bp +$3,226.51 / 1.14. Breakeven
41.02bp RT pooled (dow 39.25bp, hammer 44.43bp) — down from
batch 63's 47.47bp as the window extended, still ~3.7x taker.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_fee_tier_sensitivity/run_winner_fee_tier_sensitivity.py
python3 -m unittest discover -s strategies/winner_fee_tier_sensitivity -t .
```

Paper only, no network in tests or runner (local CSVs).
