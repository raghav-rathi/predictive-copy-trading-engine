# carry_leave_one_coin_out — Calibration (batch 81)

## Question
Drop-one-leg robustness of the always-on carry basket: if any leg becomes unavailable, does the remaining 2-coin basket still clear the 4.5% APR gate?

## Gate (pre-registered, before running)
PASS iff every 2-coin basket (maker-haircut 9bp, 2% spot drag) has net APR >= 4.5%. Thresholds not retuned after seeing results.

## Method
Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
