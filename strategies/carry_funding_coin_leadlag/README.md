# carry_funding_coin_leadlag (batch 71)

FAIL — no tradeable cross-coin funding lead: best lagged
rho over -24..+24h is 0.056 (ETH->HYPE @+4h) vs the 0.20
gate. Co-movement is contemporaneous only (BTC-ETH rho0
0.219; BTC-HYPE 0.047; ETH-HYPE -0.006).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_coin_leadlag/run_carry_funding_coin_leadlag.py
python3 -m unittest discover -s strategies/carry_funding_coin_leadlag -t .
```

Paper only, no network in tests or runner (local CSVs).
