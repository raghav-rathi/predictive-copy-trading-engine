# Calibration — markout_v2 (batch 60)

Thresholds fixed a priori (before the live run, same gate as
batches 57–59, ledger experiment #2). Nothing below was tuned
to the run's output, and no parameter was adjusted after
seeing any number.

## Fixed before the run

| Choice | Value | Why |
|---|---|---|
| Windows | W1 2026-11-19 14:00 → 2026-11-29 14:00 UTC; W2 2026-11-29 14:00 → 2026-12-09 14:00 UTC (10 days each) | Zhai-style adjacent 10-day windows, ending at the shared backtest-window end (Dec 9 14:00 UTC) |
| Replication split | R1 2026-12-05 03:28 → 2026-12-07 08:44 UTC; R2 2026-12-07 08:44 → 2026-12-09 14:00 UTC (~53.3h each) | The 1m archive's full span split at its midpoint — the only pair where the 60s horizon has coverage in BOTH windows |
| Horizons | 60s / 300s / 600s | The horizons the grids can resolve; 10s is NOT attempted (public REST cannot resolve it) |
| Gate | Spearman rho > 0.3, n >= 8 qualifying wallets; replication target n >= 30 | Ledger experiment #2 gate, unchanged since batch 57; the n >= 30 target is the batch-60 brief (up from n = 17 in batch 59) |
| Qualification | >= 10 fills in EACH window + computable markout in both | Same as batches 57–59 |
| Markout | Notional-weighted signed markout, `dir`-first signing | Zhai definition; `dir` first per the batch-57 signing lesson (side "A" = ask/sell is only a fallback) |
| Price source | 60s: local 1m archive (BTC/ETH/HYPE) + live 1m fallback (other coins); 300s/600s: live 5m cache; close of the candle containing t + horizon | Same convention as batches 57–59; archive-first so archive coins never hit the network |
| Universe | 15 vaults + top-80 leaderboard by 30d volume | Vault list in-repo (`markout_universe/vault_targets.json`); leaderboard via `markout_universe.fetch.build_universe` |
| Timebox | 45 min for fill fetching | Longer than batch 59's 25 min because the window is 20 days, not 3 days |
| Re-query check | 3 wallets, 24h slice, re-queried twice | Evidences the batch-59 `userFillsByTime` time-variance finding on this run's own data |

## No PnL tuning

No threshold, window, horizon, or wallet filter was chosen
to maximise any PnL, markout, or rho in this run. The 60s
result is reported alongside the 300s and 600s results on
the same wallets, and the 10-day 60s persistence is reported
as INCONCLUSIVE (zero W1 coverage) rather than hidden or
replaced by the replication number.

## Limitations (read before quoting any number)

1. **60s coverage starts Dec 5.** The 1m archive (and live
   1m retention) cannot score 60s markouts before Dec 5
   03:27 UTC. The 10-day 60s persistence is INCONCLUSIVE by
   construction; the replication split is the 60s test, and
   it covers ~4.4 days, not 10.
2. **5m coverage starts ~Nov 22.** W1's first ~3 days have
   no 5m prices, so the 300s/600s W1 scores are computed on
   W1's Nov 22–29 tail only. Coverage counts are reported per
   horizon per window.
3. **Single window pair.** One 10-day pair and one
   replication pair: a rho on n ≈ 30 over ~53h windows is
   suggestive, not established. Zhai's paper uses 10-day
   windows on a much larger wallet set.
4. **Single-window traders dominate the universe.** Most
   leaderboard wallets trade in only one window or not at
   all; the qualifying n is the wallets active in both
   windows, not a random sample of traders.
5. **Fills-only PnL / drawdown.** Net PnL (Σ closedPnl −
   fee) and max drawdown use fills only; open positions are
   NOT marked to market. Treat DD as a lower bound.
6. **1m close as the markout price.** The price at t + Δ is
   the close of the 1m candle containing t + Δ — a
   minute-quantized proxy for the true mid, not a trade or
   L2 mid. Up to ±1 minute of price staleness at 60s.
7. **No 10s horizon.** Public REST 1m candles cannot
   resolve 10s markouts; no 10s number is reported anywhere
   in this unit.
8. **`userFillsByTime` time-variance.** Batch 59 found the
   endpoint returns time-varying answers for the same wallet
   + range (LB#2: 21,195 → 0 on re-query). Fill counts are
   lower bounds; this run re-queries three 24h slices twice
   and records the counts (see BACKTEST.md).
9. **Transient endpoint errors.** `candleSnapshot` throws
   `IncompleteRead` under load and `api_post` does not retry
   it (it is not in its retryable set) — the retention probe
   in this run retries 3× with backoff and records the error
   instead of crashing; per-chunk fill fetches already catch
   all exceptions and record them.
