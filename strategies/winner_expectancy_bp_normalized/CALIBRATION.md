# winner_expectancy_bp_normalized — Calibration (batch 81)

## Question
Per-trade expectancy in bp of entry notional — the unit of the ledger >15bp cost hurdle — pooled, per coin, per underlying.

## Gate (pre-registered, before running)
PASS iff pooled mean net bp/trade >= 15bp AND every coin's mean net bp > 0 (haircut). Thresholds not retuned after seeing results.

## Method
Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
