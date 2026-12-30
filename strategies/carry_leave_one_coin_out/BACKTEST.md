# carry_leave_one_coin_out — backtest (batch 81)

Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
6,976 aligned funding hours. Full basket net $1,256.82 APR 5.26% (haircut). Drop BTC (ETH+HYPE) $925.38 / 5.81%; drop ETH (BTC+HYPE) $935.16 / 5.87%; drop HYPE (BTC+ETH) $653.10 / 4.10%. Singles: BTC 4.16%, ETH 4.04%, HYPE 7.58%. Taker/maker-naive move APRs by ~0.02-0.08pp only.
Verdict: **FAIL** — losing the HYPE leg drops the basket below gate (4.10% < 4.5%). The carry book is a HYPE trade with diversifiers, not a three-legged stool: leg-availability risk on HYPE (borrow, delisting, venue) is the binding operational risk, ahead of entry cost (batch 80) and timing (batch 79).
