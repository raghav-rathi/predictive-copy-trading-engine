# winner_median_expectancy (batch 74)

FAIL — pooled haircut interquartile mean -$22.02/trade (gate > 0)
and median -$31.94 (gate >= -$25), vs mean +$27.02. The typical
trade loses; the middle half of trades (q25 -$109.56, q75
+$112.71, n=181) averages negative, and the 10% trimmed mean is
-$2.64. Only 42.4% of trades are net positive and 37.7% beat the
mean (mean-median gap +$58.96). Both underlyings fail the same
way (dow IQM -$18.25 / median -$27.82; hammer -$28.81 / -$43.48).
The pooled mean is carried by the right tail, not the centre.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_median_expectancy/run_winner_median_expectancy.py
python3 -m unittest discover -s strategies/winner_median_expectancy -t .
```

Paper only, no network in tests or runner (local CSVs).
