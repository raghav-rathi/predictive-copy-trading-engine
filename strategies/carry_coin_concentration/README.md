# carry_coin_concentration (batch 66)

Per-coin decomposition of always-on funding carry
(carry_deployment methodology: 11bp maker RT once, spot-drag
scenarios, funding bound to the batch-66 window, 6,616h).

Verdict: **PASS** — every leave-one-coin-out basket earns
> 0% net APR after 2% spot drag (worst: excl-HYPE 3.96%)
and no coin exceeds 60% of gross funding income (HYPE
largest at 44.3%). Concentration is real but not load-bearing
at the gate drag; at 5% drag excl-HYPE falls to 0.96%.
Upper bound — spot basis unmodelled. See CALIBRATION.md /
BACKTEST.md.

```bash
python3 strategies/carry_coin_concentration/run_carry_coin_concentration.py
python3 -m unittest strategies.carry_coin_concentration.test_carry_coin_concentration
```

Paper only, no network in tests or runner (local funding CSVs).
