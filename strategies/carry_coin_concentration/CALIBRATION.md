# carry_coin_concentration — calibration (batch 66, pre-registered)

Question: how concentrated is always-on funding carry by coin?
carry_deployment (batch 62) passed its basket gate but flagged
HYPE-dependence in prose (BTC/ETH alone below the 4.5% bar);
carry_stress (batch 63) failed at 5% drag. This unit makes the
concentration a gated number: per-coin APRs, income shares, and
leave-one-coin-out (LOCO) baskets.

Method: carry_deployment's always-on methodology verbatim —
short perp + long spot, collect hourly funding_rate, $10k
notional per coin (basket $10k total equal-weight; APRs
scale-free), maker both-legs 11bp round trip paid once, spot-leg
drag scenarios 0% / 2% / 5% APR. Funding window bound to the
batch-66 candle window t in [1773525600000, 1797343200000)
(6,616h, 2026-03-14T22:00Z to 2026-12-15T14:00Z exclusive) even
though the funding cache starts earlier — pre-window rows are
excluded. Per coin: gross APR, net APR at 2% and 5% drag, share
of total gross funding income (per-$10k gross $ over the sum of
the three), negative-funding hour share. LOCO baskets: mean
funding rate of the remaining two coins on common in-window
timestamps, same cost/drag accounting. Full 3-coin basket
reported for reference. Upper bound as in batch 62: realised
spot basis PnL, maker non-fill, ADL, downtime unmodelled; APR on
notional, not on spot+margin total capital.

Gate (fixed before running): PASS only if every leave-one-coin-
out basket earns > 0% net APR after 2% spot drag AND no single
coin contributes > 60% of total gross funding income. Rationale:
> 0% LOCO means no coin is load-bearing for solvency of the
carry book at the gate drag; <= 60% income share means the
basket is not one coin wearing a basket costume. 5%-drag LOCO
is sensitivity, not gated.
