# carry_funding_dispersion (batch 70)

FAIL — dispersion is large (mean max-min spread 0.111 bp/hr =
9.74pp APR; rotation-gain upper bound 4.61pp APR, gate >=2.0pp)
but not persistent at a daily horizon: spread lag-24h
autocorrelation 0.162 < 0.2 gate. The upper bound is ex-post
and before rotation costs; a causal daily rotation cannot be
assumed to capture it.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_dispersion/run_carry_funding_dispersion.py
python3 -m unittest discover -s strategies/carry_funding_dispersion -t .
```

Paper only, no network in tests or runner (local CSVs).
