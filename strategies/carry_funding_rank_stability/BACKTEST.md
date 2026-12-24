# carry_funding_rank_stability — backtest (batch 75)

Window t in [1773525600000, 1798120800000); 6,832 aligned
funding hours, 284 near-full days, 270 trailing/next-7d
observations. Basket APR 7.35% (funding income only, spot
drag not modelled). Top-coin persistence 0.526, mean Kendall
tau 0.240, tau positive on 71.9% of days. Leader shares:
HYPE 64.1%, ETH 24.4%, BTC 11.5%.

Verdict: **FAIL** the pre-registered gate — the tau leg passes
but persistence misses 0.55. Honest read: the ranking carries
some signal (tau 0.24, positive 72% of days) but the single
leader slot — the thing a rotation trade actually buys — is
unstable day to day, even with HYPE structurally on top two
days in three. Consistent with batch 64's small monthly-
rotation gain being mostly HYPE overweight, not timing skill,
and batch 74's 5.9h funding half-life. Carry stays always-on
basket; no rotation sizing.
