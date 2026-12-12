# carry_stress (batch 63)

Fragility audit of batch 62's carry_deployment basket (5.18% net
APR after 2% spot drag): funding haircuts, sign-flip episodes,
5% drag, rotation/exit cost shocks, half-split. Reuses
carry_deployment code by import. Funding window stated
explicitly: batch-62 window, cache ends 2026-12-11 13:00 UTC
(~1d stale vs Dec-12 candles; not silently mixed).

**Verdict: FAIL.** Unstressed replicates exactly (5.18%, +0.001pp),
but stressed (funding ×0.5 + 5% drag) basket APR is **-1.48%**.
The basket survives funding halving at 2% drag (+1.52%) and 5%
drag unhalved (+2.18%), but not both. Weekly rotation alone
kills it (-0.54%); monthly rotation leaves 3.86%. Carry is
back-loaded: second half 6.33% vs first 3.74% APR @2% drag.

Run: `python3 strategies/carry_stress/run_carry_stress.py`
Tests: `python3 -m unittest strategies.carry_stress.test_carry_stress`
Paper only. See CALIBRATION.md, BACKTEST.md.
