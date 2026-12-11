# selection_correction (batch 62)

Multiple-testing audit, not a strategy. Batch 61 (`winner_placebo`)
found a combined sign-flip p ≈ 0.0011 for the registry winners
`day_of_week_effect` + `hammer` — but they were selected from hundreds
of strategies tried on overlapping data (678 strategy dirs on main).
This unit prices that selection:

- **Expected false positives** at α=0.05 for 100 / 300 / 678 trials
  (5.0 / 15.0 / 33.9), plus P(≥1 false positive).
- **Bonferroni-adjusted p** (rank-free, FWER) and **BH-adjusted q**
  under the best-case rank assumption (these p-values are the 3
  smallest of the family; BH controls FDR, not FWER), plus the exact
  Sidak familywise p, at each trial count.
- **Best-of-N null simulation** — 2,000 seeded reps; each null
  strategy is a random sign assignment to the pooled winners' 351
  |trade PnLs|; distribution of max t / max |t| over N=100/300/678
  null strategies vs the observed combined t=3.264.

Gate pre-registered in `CALIBRATION.md`: PASS only if the combined
Bonferroni-adjusted p < 0.05 at 678 trials. **Verdict: FAIL**
(adjusted p = 0.746). Results in `BACKTEST.md` / `results.json`.

Diagnostic on the same dow+hammer trade set as `winner_placebo` /
`winner_subperiod` — NOT double-counted as new alpha. Window:
t in [1773525600000, 1796997600000) (2026-03-14 22:00 UTC →
2026-12-11 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin
per underlying, maker-haircut 9bp RT primary (taker 11bp sensitivity),
funding off, paper only. The p-values being corrected are batch 61's,
read verbatim from `winner_placebo/results.json`.

Run: `python3 strategies/selection_correction/run_selection_correction.py`
Tests: `python3 -m unittest discover -s strategies/selection_correction -t .`
