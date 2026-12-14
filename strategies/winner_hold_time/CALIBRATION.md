# winner_hold_time — calibration (batch 65, pre-registered)

Question: how long does the pooled dow+hammer book actually hold,
and is expectancy spread across hold durations or concentrated in
one bucket? Ledger context: copying sub-1h-hold wallets is on the
stop-doing list; a winner book whose edge lived in <=4h holds would
be latency-sensitive in a way the slow maker thesis assumes away.

Method: rerun pooled book (haircut 9bp primary, taker 11bp
sensitivity, window [1773525600000, 1797256800000)); hold =
(exit_t - entry_t) in hours; buckets <=4h, 5-12h, 13-24h, 25-72h,
>72h partition the same trades. Per-slug median/mean hold reported.

Gate (fixed before running): PASS only if pooled median hold
>= 4h AND >= 3 buckets with >= 20 trades are net-positive.
Diagnostic only; no bucket is a standalone book.
