# carry_always_on_entry_timing (batch 79)

PASS — entry date moves the always-on carry outcome a lot,
but the typical start clears the gate and no start lost
money. 60d holds (229 daily starts, 9bp RT, 2%/yr drag):
median net APR 5.60%, mean 5.32%, p10 2.26%, p25 4.88%,
p75 6.71%, p90 6.98%, min 0.84% (start 2026-03-29), max
7.38% (start 2026-08-09); 77.7% of starts >= 4.5%, 0%
<= 0. 90d holds (199 starts): median 6.09%, p10 2.93%,
min 2.38%, max 7.41%; 82.4% >= 4.5%, 0% <= 0. Taker 11bp
medians 5.48% / 6.01%. Starts overlap heavily — this is
entry-date sensitivity inside one funding climate, not
independent draws.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_always_on_entry_timing/run_carry_always_on_entry_timing.py
python3 -m unittest discover -s strategies/carry_always_on_entry_timing -t .
```

Paper only, no network in tests or runner (local CSVs).
