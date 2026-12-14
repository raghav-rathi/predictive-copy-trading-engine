# carry_funding_persistence — backtest (batch 65)

Unconditional funding APR: BTC 6.13%, ETH 6.09%, HYPE 9.73%.
Trigger episodes (24h mean > 0.0025%/hr, non-overlapping):
BTC 0, ETH 0, HYPE 6; HYPE conditional next-168h APR 16.43%
(median 17.09%, all 6 forward-positive) — above the 4.5% gate
level but n=6 pooled vs >=30 required: FAIL.

Persistence context: median positive funding run 4h (BTC/ETH),
5h (HYPE); lag-24h autocorr 0.40/0.39/0.15, lag-168h ~0.1/0.
Funding persistence exists at 1d, decays by 1w, and the
0.0025%/hr trigger sits above what BTC/ETH funding reaches in
this window — a trigger calibrated to a richer regime.
