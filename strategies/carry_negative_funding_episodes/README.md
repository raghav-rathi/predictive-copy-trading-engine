# carry_negative_funding_episodes (batch 70)

FAIL — the basket bleeds in only 9.3% of hours (gate <=20%),
but the worst rolling 7-day basket funding APR is -5.21%,
below the -2% gate. Negative episodes are short (median 1h,
p90 4h, max 29h) yet cluster into genuinely negative weeks
a carry holder must sit through.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_negative_funding_episodes/run_carry_negative_funding_episodes.py
python3 -m unittest discover -s strategies/carry_negative_funding_episodes -t .
```

Paper only, no network in tests or runner (local CSVs).
