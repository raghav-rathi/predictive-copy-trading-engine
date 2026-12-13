# Winner side split — Calibration

## Gate (pre-registered, before running)

Question: is the dow+hammer pooled edge two-sided, or is one
direction carrying a losing other side? Ledger context: hammer
was registered ETH-driven with longs +$4,398 vs shorts −$732
(batch-49-era window); dow is long-Monday / short-Thursday by
construction, so its side split is also a leg split.

**PASS (two-sided edge) only if BOTH hold** under the primary
maker-haircut 9bp RT cost model:

1. **both pooled sides net-positive** (all longs > $0 AND all
   shorts > $0, both underlyings pooled per side), AND
2. **each slug has at least one net-positive side with ≥30
   trades** (day_of_week_effect and hammer separately).

Anything else is FAIL (one-sided edge), reported as-is. The
taker 11bp model is a sensitivity read only and cannot flip
the verdict. No threshold was tuned after seeing numbers;
this gate section was written before the runner was executed.

## Method / honesty notes

- Same pooled book as `winner_coin_split` / `volatility_regime_gate`:
  dow+hammer signal frames on `data/candles/{BTC,ETH,HYPE}_1h.csv`,
  window [1773525600000, 1797170400000) (2026-03-14 22:00 →
  2026-12-13 14:00 UTC excl.), cascade_filter_v2 risk configs
  (maker-haircut 9bp RT primary, taker 11bp sensitivity), $10k
  per (slug, coin) sub-book, `winner_placebo.placebo.combine_results`
  for pooled Sharpe/maxDD, warmups from each underlying.
- Per-side / per-(slug,side) / leave-one-side-out numbers are a
  **diagnostic partition of the same closed trades** — per-side
  nets sum to the pooled net (checked in-run); leave-one-side-out
  books are exactly the opposite side's partition and overlap
  the pooled book by construction. Never double-count subsets
  as separate books. No long-only/short-only reruns: partitioning
  closed trades answers the decomposition question without the
  path-dependence a rerun would introduce (a rerun's sizing and
  position collisions would differ, so it would not decompose
  this book).
- Each (slug, coin) sub-book compounds its own $10k, so side
  nets inherit that sizing convention, exactly as the pooled
  book does.
- In-sample diagnostic on selection-biased winners (selection
  correction failed, batch 62): a PASS means "not obviously
  one-sided", not "edge confirmed". Forward paper is the arbiter.

Result: **PASS** — both pooled sides net-positive (long
+$5,401.64 / 212 trades PF 1.49; short +$5,451.96 / 139
trades PF 1.87) and each slug has a ≥30-trade positive side
(dow short +$6,145.38/117; hammer long +$4,294.66/98),
haircut model; taker sensitivity agrees in sign everywhere.
Caveat PASS does not erase: balance is compositional — dow
longs are thin (PF 1.19) and hammer shorts lose gross
(−$512.79 gross, −$693.42 net, 22 trades). See BACKTEST.md.
