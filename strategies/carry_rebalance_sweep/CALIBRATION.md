# Calibration — carry_rebalance_sweep (batch 64)

## Gate (pre-registered, before running)
Question: does rotating the always-on funding-carry book into the
highest trailing-7d funding coin beat holding the equal-weight
basket, after rotation costs?

**PASS only if** some rotation frequency (monthly / weekly / daily)
beats never-rotate net APR by **> 0.5pp** after costs, at 2% spot
drag. Anything else is FAIL (rotation is churn — consistent with
carry_stress, where weekly rotation cost alone took the basket to
-0.54% APR). No threshold tuned after seeing numbers.

## Method / definitions (fixed a priori)
- Funding window stated explicitly: t in [1773525600000,
  1797170400000) (2026-03-14 22:00 -> 2026-12-13 14:00 UTC excl.),
  data/funding/{BTC,ETH,HYPE}_1h.csv, common timestamps, $10k
  notional. Baseline replication first: equal-weight basket on the
  batch-62 window [1773525600000, 1796997600000) must reproduce
  carry_deployment's 5.18% net APR after 2% spot drag.
- Never-rotate: equal-weight basket (mean funding rate), held the
  whole window; 11bp maker RT once (both legs, entry+exit), spot
  drag scenarios 0% / 2% / 5% APR as carry_deployment.
- Rotation books hold the equal-weight basket for the first 168h
  (trailing-7d lookback must exist in-window; no pre-window data
  used for signals), then rotate the whole book into the single
  coin with highest trailing-168h mean funding (ties: first in
  BTC/ETH/HYPE order). Frequencies: monthly = every 720h, weekly
  = every 168h, daily = every 24h, first rotation at start+168h
  for all three.
- Rotation cost: 11bp RT on rotated notional (maker legs).
  Rotated fraction = 0 if target unchanged; 2/3 leaving the
  equal-weight basket for one coin; 1.0 switching coin-to-coin.
  Initial entry + final exit 11bp RT once on full notional for
  every book, as carry_deployment.
- APR denominator $10k notional (not spot+margin total capital);
  upper-bound accounting inherited: spot basis PnL, maker
  non-fill, ADL, downtime unmodelled. One window, in-sample
  rotation rule; a PASS is not forward evidence.

## Outcome (recorded after the run; gate above unchanged)
**PASS.** Baseline replicated exactly (5.18%, +0.001pp).
Monthly rotation 5.94% net APR @2% drag vs never 5.17%:
+0.77pp > +0.5pp gate. Weekly 3.87% (-1.30pp), daily 2.33%
(-2.85pp) — churn, as carry_stress suggested. Monthly occupancy
HYPE 76%: uplift is HYPE-regime concentration, 9 decisions.
See BACKTEST.md.
