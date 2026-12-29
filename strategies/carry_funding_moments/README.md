# carry_funding_moments (batch 80)

PASS — basket funding income is a drip, not spikes: the
top-decile hours contribute only 20.9% of net income
(top-1% hours 4.7%), far under the 50% gate. Hourly
basket funding: mean 0.084bp/h (7.37% gross APR), std
0.067bp, skew 0.30, excess kurtosis 8.37; median hour
0.096bp, p95 pinned at 0.125bp (the modal/default rate),
9.0% of hours negative, longest negative run 29h. Per
coin the shapes differ sharply: BTC/ETH are left-skewed
(-1.24 / -1.87) with median and p99 both at the 0.125bp
default — income capped, downside open, ~17.5% negative
hours. HYPE is the mirror: skew +3.25, excess kurtosis
41.3, p99 0.625bp, top-decile share 25.6%, top-1% 8.7%
— spikier, as expected, but still not spike-dependent.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_moments/run_carry_funding_moments.py
python3 -m unittest discover -s strategies/carry_funding_moments -t .
```

Paper only, no network in tests or runner (local CSVs).
