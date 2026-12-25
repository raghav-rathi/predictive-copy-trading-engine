# carry_funding_extreme_events (batch 76)

FAIL — vacuously: zero basket-mean extreme hours in either
direction over 6,856 hours. Basket rate max +0.00687%/h,
min −0.00325%/h, never reaching the ±0.01%/h threshold, so
clustering, forward APR and 72h retention are all undefined
(n/a) and the gate cannot pass. Basket-mean funding on
BTC/ETH/HYPE simply does not spike to 0.01%/h in this
window — averaging three coins dilutes single-coin spikes
(post-hoc sanity check: HYPE alone printed 21 hours
> 0.01%/h, BTC/ETH none, no coin printed < −0.01%/h).
Spike-entry carry on the basket is unfireable as specified;
the always-on book is the only way this funding gets
harvested. Basket APR 7.36% unconditional.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_extreme_events/run_carry_funding_extreme_events.py
python3 -m unittest discover -s strategies/carry_funding_extreme_events -t .
```

Paper only, no network in tests or runner (local CSVs).
