# carry_funding_persistence — calibration (batch 65, pre-registered)

Question: does the ledger's carry-v2 entry trigger — trailing-24h
mean funding > 0.0025%/hr — actually predict elevated funding over
the next 7 days, or is funding mean-reverting at that horizon?
Batch 61 falsified the selective trigger on basket APR (always-on
won); batch 64 showed monthly rotation adds +0.77pp in-sample.
This tests the trigger's raw predictive content directly, per
coin, before any book accounting.

Method: hourly funding BTC/ETH/HYPE, window
[1773525600000, 1797256800000). Trigger episodes: first hour the
trailing-24h mean crosses above 0.0025%/hr, non-overlapping
(next episode only after the forward 168h window ends). Forward
stat: mean funding over the next 168h, as APR. Baselines:
unconditional mean APR and forward APR after non-trigger hours
(sampled on the same non-overlapping grid). Sign-run lengths and
lag-24h/168h autocorrelation reported as persistence context.
Upper-bound accounting: funding only, no spot drag/fees — the
gate is on gross conditional APR vs the ledger's 4.5% net gate,
so passing is necessary, not sufficient.

Gate (fixed before running): PASS only if pooled conditional
next-7d APR > 4.5% across >= 30 episodes. Diagnostic only.
