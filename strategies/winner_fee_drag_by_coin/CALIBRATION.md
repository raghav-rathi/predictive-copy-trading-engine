# winner_fee_drag_by_coin — Calibration (batch 81)

## Question
Fee-drag decomposition by coin/underlying: fees as share of gross winning PnL, fees/trade, expectancy.

## Gate (pre-registered, before running)
PASS iff every coin's fee share of gross wins < 25% AND expectancy > 0 (haircut). Thresholds not retuned after seeing results.

## Method
Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
