# carry_smoothed_gate (batch 78)

FAIL — smoothing helps but not enough at basket level. The
trailing-72h-mean basket gate (>= 1.25e-5/hr) was ON 11.2%
of defined hours in 11 runs: median 34.0h, mean 69.5h, max
148h — vs the hourly-print gate's 1h median (batch 77), a
34x persistence improvement, still short of the 72h gate.
The signal leg passed: ON-conditional forward-7d APR 9.44%
vs 7.41% unconditional. Per coin, only ETH clears both legs
(median ON run 197h, 9.97% vs 6.26%); BTC 50.5h, HYPE 54.0h.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_smoothed_gate/run_carry_smoothed_gate.py
python3 -m unittest discover -s strategies/carry_smoothed_gate -t .
```

Paper only, no network in tests or runner (local CSVs).
