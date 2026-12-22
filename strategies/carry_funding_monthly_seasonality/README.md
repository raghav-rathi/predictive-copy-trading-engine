# carry_funding_monthly_seasonality (batch 73)

FAIL — carry income is seasonal in this window: the basket's
full-month (Apr–Nov) funding APR spans 1.28% (Apr) to 9.57%
(Aug), a spread of 8.30pp against a <=6.0pp gate. April
contributed only 1.8% of net income; Jul–Oct each contributed
13–14%. Partial Mar (5.21% APR) and Dec (7.94%) are flagged
and excluded from the gate. Basket APR 7.34%, net +$1,706
on $30k over 6,784 aligned hours.

Motivation: batch 72 showed carry income is flat across the
UTC day; this checks the calendar axis — whether a holder
starting in a weak month collects little while still carrying
spot/margin risk. In 2026, yes: April was near-zero for the
basket and negative for BTC/ETH individually.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_monthly_seasonality/run_carry_funding_monthly_seasonality.py
python3 -m unittest discover -s strategies/carry_funding_monthly_seasonality -t .
```

Paper only, no network in tests or runner (local CSVs).
