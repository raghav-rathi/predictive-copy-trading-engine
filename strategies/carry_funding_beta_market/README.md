# carry_funding_beta_market (batch 76)

PASS — basket daily funding income vs BTC daily log return
corr +0.022 (gate |corr| <= 0.30), beta +$0.03 per 1% BTC move
on $30k basket notional, down-day corr -0.049 over 144 down
days of 285. Mean basket income $6.12/day on BTC down-days vs
$5.97/day on up-days: the funding leg does not dry up in
selloffs in this window. Basket APR 7.36% (funding income
only). Carry income is empirically market-uncorrelated here —
the diversifier claim survives for the funding leg (spot leg
and hedge slippage are separate, unmodelled risks).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_beta_market/run_carry_funding_beta_market.py
python3 -m unittest discover -s strategies/carry_funding_beta_market -t .
```

Paper only, no network in tests or runner (local CSVs).
