# Winner coin split — Calibration

## Gate (pre-registered, before running)

Question: is the dow+hammer pooled edge broad-based across coins,
or single-coin concentration wearing a pooled costume?

**PASS (edge not single-coin) only if BOTH hold** under the primary
maker-haircut 9bp RT cost model:

1. **≥ 2 of 3 coins net-positive** (BTC/ETH/HYPE, both underlyings
   pooled per coin), AND
2. **every leave-one-coin-out book net-positive** (pooled minus
   BTC, minus ETH, minus HYPE each still > $0).

Anything else is FAIL, reported as-is. The taker 11bp model is a
sensitivity read only and cannot flip the verdict. No threshold
was tuned after seeing numbers; this file's gate section was
written before the runner was executed.

Result: **PASS** — 3/3 coins net-positive (BTC +$1,994.62,
ETH +$6,419.35, HYPE +$2,439.63) and every LOCO book positive
(excl-BTC +$8,858.98, excl-ETH +$4,434.25, excl-HYPE +$8,413.97),
haircut model; taker sensitivity agrees in sign everywhere.
Caveat that PASS does not erase: ETH is 59% of pooled net and
hammer|ETH alone is 75% of hammer's net — broad-based in sign,
ETH-concentrated in magnitude. See BACKTEST.md.

## Method / honesty notes

- Same pooled book as `volatility_regime_gate`: dow+hammer signal
  frames on `data/candles/{BTC,ETH,HYPE}_1h.csv`, window
  [1773525600000, 1797084000000) (2026-03-14 22:00 → 2026-12-12
  14:00 UTC excl.), cascade_filter_v2 risk configs, $10k per
  (slug, coin) sub-book, `winner_placebo.placebo.combine_results`
  for pooled Sharpe/maxDD.
- Per-coin / per-(slug,coin) / LOCO numbers are a **diagnostic
  partition of the same closed trades** — per-coin nets sum to
  the pooled net (checked in-run); LOCO books overlap by
  construction. Never double-count subsets as separate books.
- Each (slug, coin) sub-book compounds its own $10k, so coin nets
  inherit that sizing convention, exactly as the pooled book does.
- Concentration context from the ledger: hammer was registered as
  ETH-driven (longs +$4,398 vs shorts −$732); dow as all-3-coins
  green in its batch-49 window. This unit re-checks both on the
  current window at honest costs. Coins are correlated, so even a
  PASS is weaker evidence than 3 independent books would be.
- In-sample diagnostic: the winners were selected on overlapping
  history (selection correction already failed, batch 62), so a
  PASS here means "not obviously one coin", not "edge confirmed".
  The forward paper clock is the real test.
