# Winner streak runs — Calibration

## Gate (pre-registered, before running)

Question: are the registry winners' (day_of_week_effect + hammer)
pooled trade outcomes serially independent when ordered by exit
time, or is there streak structure (clustering / alternation) that
a streak-chasing or streak-fading overlay could exploit — or that
would make the pooled Sharpe/expectancy overstate the effective
sample size?

Method fixed in advance: pool every closed trade from the dow+
hammer book, order by **exit time** (ties broken by entry time,
then slug/coin for determinism), sign = win if net PnL > 0 else
loss. Compute: Wald–Wolfowitz runs test on the sign sequence
(normal approximation, no continuity correction), lag-1
autocorrelation of net PnL, longest win/loss streaks vs a seeded
permutation null (2000 shuffles of the sign sequence), and mean
net PnL of the trade following a loss vs following a win.

**PASS (no exploitable serial dependence / no streak-chasing)
only if BOTH hold** under the primary maker-haircut 9bp RT model:

1. **runs-test |z| < 1.96**, AND
2. **|lag-1 autocorrelation of net PnL| < 0.15**.

Anything else is FAIL (serial dependence present), reported
as-is. Streak-vs-permutation and after-win/after-loss numbers are
reported as supporting evidence and cannot flip the verdict. The
taker 11bp model is a sensitivity read only. No threshold was
tuned after seeing numbers; this file's gate section was written
before the runner was executed.

Result: **FAIL** on both legs — runs-test z = −5.28 (125 runs vs
173.6 expected iid, p = 1.3e-07) and lag-1 autocorrelation
+0.378, haircut model; taker sensitivity identical in substance.
Longest loss streak 17 vs 9.28 permutation mean (P ≥ obs 0.008);
after-win +$92.92/trade vs after-loss −$16.83. Decomposition:
entirely day_of_week_effect (z = −5.36, lag-1 +0.436; same
weekday signal on 3 coins simultaneously, exits cluster as
correlated triplets); hammer is iid-clean (z = −0.06,
lag-1 −0.031). Bite: effective sample size ≪ 351 and drawdowns
cluster; not a streak-chasing signal. See BACKTEST.md.

## Method / honesty notes

- Same pooled book as `winner_coin_split`: dow+hammer signal
  frames on `data/candles/{BTC,ETH,HYPE}_1h.csv`, window
  [1773525600000, 1797170400000) (2026-03-14 22:00 → 2026-12-13
  14:00 UTC excl.), cascade_filter_v2 risk configs, $10k per
  (slug, coin) sub-book, `winner_placebo.placebo.combine_results`
  for pooled Sharpe/maxDD.
- One pooled trade set ordered once — **never double-counted**.
  Sub-books overlap in time (up to 6 concurrent positions across
  slug×coin), so exit-time ordering interleaves correlated trades:
  same-market moves can close several trades near-simultaneously,
  which can manufacture apparent streaks (or mask them). This is
  a property of the pooled book as traded, named here so a FAIL
  is not over-read as a per-strategy timing signal.
- Net PnL magnitudes inherit per-sub-book compounding ($10k each),
  so lag-1 autocorrelation mixes sizing drift with outcome
  dependence; the sign-based runs test is sizing-free and is the
  cleaner of the two gate legs.
- In-sample diagnostic on selection-biased winners (selection
  correction already failed, batch 62): a PASS means "no obvious
  streak structure to exploit or fear", not "edge confirmed".
  The forward paper clock is the real test.
