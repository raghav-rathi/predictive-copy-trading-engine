# carry_funding_weekday_profile (batch 76)

PASS — basket weekday APR spread 1.47pp (gate <= 3.0pp):
Fri richest at 8.12%, Sun poorest at 6.65%, Mon 7.64%, other
days 7.06–7.36%. Kruskal-Wallis H=19.98, df=6, p=0.0028 on
hourly basket rate — nominally significant but hourly funding
is autocorrelated, and a 1.47pp spread on a 7.36% basket APR
is not worth timing entries/exits (and paying spread/fees)
around. Per-coin spreads: BTC 1.81pp, ETH 1.30pp, HYPE
3.59pp (Fri 11.42% vs Wed 7.84%) — HYPE carries most of what
weekday structure exists. Keep carry always-on.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_weekday_profile/run_carry_funding_weekday_profile.py
python3 -m unittest discover -s strategies/carry_funding_weekday_profile -t .
```

Paper only, no network in tests or runner (local CSVs).
