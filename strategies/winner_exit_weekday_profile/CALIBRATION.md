# winner_exit_weekday_profile — Calibration (batch 81)

## Question
Pooled PnL by UTC weekday of exit — the remaining calendar axis after entry-weekday (dow design) and exit-hour (batch 78) audits.

## Gate (pre-registered, before running)
PASS iff max gated weekday (n>=10) share of net <= 40% AND >= 4 gated weekdays positive (haircut). Thresholds not retuned after seeing results.

## Method
Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
