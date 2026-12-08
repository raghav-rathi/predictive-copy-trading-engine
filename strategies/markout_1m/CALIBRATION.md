# Calibration — markout_1m (batch 59)

Thresholds fixed a priori (before the live run, same gate as
batches 57–58, ledger experiment #2). Nothing below was tuned
to the run's output, and no parameter was adjusted after
seeing any number.

## Fixed before the run

| Choice | Value | Why |
|---|---|---|
| Windows | W1 2026-12-05 12:00 → 2026-12-07 00:00 UTC; W2 2026-12-07 00:00 → 2026-12-08 12:00 UTC (36h each) | Two adjacent windows inside the retained 1m range (retention floor ~2026-12-05 03:00 UTC, verified live before the run) |
| Horizons | 60s / 300s / 600s, all from the 1m grid | The horizons the 1m grid can resolve; 10s is NOT attempted (public REST cannot resolve it) |
| Gate | Spearman rho > 0.3, n >= 8 qualifying wallets | Ledger experiment #2 gate, unchanged since batch 57 |
| Qualification | >= 10 fills in EACH window + computable markout in both | Same as batches 57–58 |
| Markout | Notional-weighted signed markout, `dir`-first signing | Zhai definition; `dir` first per the batch-57 signing lesson (side "A" = ask/sell is only a fallback) |
| Price source | Close of the 1m candle containing t + horizon | Same convention as batches 57–58 |
| Universe | 15 vaults + top-40 leaderboard by 30d volume | Vault list in-repo (`markout_universe/vault_targets.json`); leaderboard only if the 25-min fetch timebox allowed — it did |
| Timebox | 25 min for fill fetching | Same as batches 57–58 |

## No PnL tuning

No threshold, window, horizon, or wallet filter was chosen
to maximise any PnL, markout, or rho in this run. The 60s
PASS (rho = 0.500) is reported alongside the 300s FAIL
(0.118) and 600s FAIL (−0.061) on the same wallets — a tuned
report would have hidden the failing horizons. The verdict
(technical pass, not robust — do not advance to slow-copy)
follows from the disagreement, not from the single passing
number.

## Limitations (read before quoting any number)

1. **36h windows, one window pair.** Zhai's paper uses
   10-day windows; 36h windows are a retention-forced
   compromise. A 60s rho of 0.500 on n = 17 over 36h is
   suggestive, not established. The cache seeded by this
   run (`data/candles_1m/`) is the path to a second,
   non-overlapping window pair — re-run the gate once ~7
   days of 1m history have accumulated.
2. **Single-window traders dominate the universe.** 18 of 55
   wallets had zero fills in both windows; 17 traded in
   exactly one window. The qualifying n = 17 is the wallets
   active in both windows, not a random sample of traders.
3. **W2 has ~2× W1's fills** (221,245 vs 108,498), driven by
   wallets inactive in W1. Window-composition differences,
   not wallet skill, can move rank correlations at this
   sample size.
4. **Fills-only PnL / drawdown.** Net PnL (Σ closedPnl −
   fee) and max drawdown use fills only; open positions are
   NOT marked to market. Treat DD as a lower bound.
5. **1m close as the markout price.** The price at t + Δ is
   the close of the 1m candle containing t + Δ — a
   minute-quantized proxy for the true mid, not a trade or
   L2 mid. The 5m-vs-1m proxy validation (wallet rho 0.928
   combined) bounds the grid error at 600s, but the 60s
   markout itself inherits up to ±1 minute of price staleness.
6. **No 10s horizon.** Public REST 1m candles cannot
   resolve 10s markouts; no 10s number is reported anywhere
   in this unit.
7. **Cache gaps.** `collect_1m.py` appends only closed
   minutes; a run that misses a day leaves a gap the
   collector does not backfill beyond the ~5,000-bar
   retention window. Check contiguity (0 gaps in the seeded
   files) before re-running the gate on cached data.
