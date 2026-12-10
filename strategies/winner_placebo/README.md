# winner_placebo (batch 61)

Falsification unit, not a strategy. The copy thesis closed in
batch 60; the only survivors are the registry winners
`day_of_week_effect` and `hammer`, in forward paper. This unit asks
whether their in-sample edge is distinguishable from luck:

- **Sign-flip permutation** — 10,000 seeded sign flips of the
  closed-trade net PnLs (maker-haircut 9bp RT), per underlying and
  pooled combined; p-values for mean and PF.
- **Entry-time-shift placebo** — all four signal columns shifted
  rigidly by k bars (fixed +24/+48/+72/+168 reported individually;
  200 seeded random k in 1..336 excluding multiples of 168, same k
  for both underlyings and all coins), full backtest rerun per
  shift. +168 is a weekday-preserving control, not a placebo.

Gate pre-registered in `CALIBRATION.md`: PASS only if combined
sign-flip p < 0.05 AND real combined net > 95th percentile of the
random-shift placebo nets. Results in `BACKTEST.md` /
`results.json`. The selection-bias caveat in CALIBRATION.md is
mandatory reading: these winners were picked from ~670 strategies,
so even a PASS is "not obviously luck within-sample", nothing more.

Window: t in [1773525600000, 1796911200000) (2026-03-14 22:00 UTC →
2026-12-10 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin
per underlying, funding off, paper only.

Run: `python3 strategies/winner_placebo/run_winner_placebo.py`
Tests: `python3 -m unittest discover -s strategies/winner_placebo -t .`
