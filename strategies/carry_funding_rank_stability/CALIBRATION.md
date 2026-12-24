# carry_funding_rank_stability — Calibration (batch 75)

## Question
Batch 64 found monthly carry rotation adds +0.77pp and batch 71
found no coin lead-lag in funding levels. Rotation only pays if
the cross-coin funding ranking persists long enough to harvest.
Does the trailing-7d APR leader stay the leader, and does the
7d ranking predict the next 7d ranking?

## Gate (pre-registered, before running)
PASS iff BOTH hold:
1. top-coin persistence >= 0.55 (trailing-7d leader is also
   next day's leader; chance with 3 coins is ~1/3 if ranks were
   random, higher if one coin structurally leads);
2. mean Kendall tau (trailing-7d vs next-7d APR vectors) >= 0.20.
FAIL means rotation chases noise. Thresholds fixed before any
batch-75 run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798120800000),
BTC/ETH/HYPE aligned on common timestamps; daily mean funding
per coin (near-full days only). For each day with a full
trailing and forward 7d window: leader persistence and Kendall
tau over the 3-coin APR vectors, averaged. Always-on carry
accounting as batch 62 ($10k/coin); funding-income diagnostic
only, spot leg/drag not modelled, no rotation trades simulated.

## Limitations
Only 3 coins: tau takes four values and one structurally-high
coin (HYPE) can manufacture persistence without any timing
skill — leader shares are reported alongside. Overlapping 7d
windows autocorrelate the observations; the mean is descriptive,
not a significance test. Persistence of rank is not persistence
of level (batch 74: funding half-life 5.9h).

Result: FAIL — top-coin persistence 0.526 vs gate >= 0.55; mean tau 0.240 vs gate >= 0.20. See BACKTEST.md.
