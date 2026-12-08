# Calibration — forward_graduation

## Cost model: maker with adverse-selection haircut (9bp round trip)

Imported from `strategies/execution_ab/cost_models.py`
(`MAKER_HAIRCUT`), not re-implemented: every paper fill is
charged `fee_rate=0.015%` + `slippage_rate=0.03%` per side,
applied to entry + exit notionals. Round trip: 2 x (0.015% +
0.03%) = **9bp**. This is the graduation model from batch 57:
dow (+$6,667) and hammer (+$3,712) graduated only because
they stayed net-positive under it.

The 3bp/side slippage is the adverse-selection haircut,
calibrated from Zhai (2026): top-ventile ("toxic") wallets'
aggressive orders show ~+3.11bp 10-second markouts after
controls. See `strategies/execution_ab/CALIBRATION.md` for the
full justification and the 2bp sensitivity variant (7bp round
trip). This package does NOT run the sensitivity variant — the
graduation bar is the 9bp model, and every fill records the
model name and round-trip bp so the cost basis is auditable.

What the model does NOT include: funding (off, same as every
batch 11–57 record), queue position, partial fills, and any
maker rebate above the 0.015% base fee.

## ALO fill rules (the new part)

`maker_fill.py` — pure functions, no I/O:

* **Entries.** A signal on bar `i` posts a limit order at
  `close[i]` (known at bar `i`'s close — no lookahead). The
  order is live on bars `i+1 .. i+6` (6 bars). It fills at the
  first bar that trades through the limit — long buy: bar low
  <= limit; short sell: bar high >= limit. A touch counts.
  Fill price is the limit price, full size, no partials.
  No fill in 6 bars -> cancelled, signal consumed, no trade.
* **Exits.** A stop / target / trail / max-hold / signal exit
  detected at bar `i`'s close posts a limit at `close[i]`
  with the same 6-bar window (long exit is a sell: fills when
  a bar's high >= limit; short exit is a buy: fills when a
  bar's low <= limit). A cancelled exit is **re-posted** at
  the next bar's close — the exit stays latched once
  triggered (a stop that fired stays fired) — until it fills.
  Each re-post counts in `exits_posted` / `exits_cancelled`
  and in the fill's `exit_reposts` / `exit_wait_bars`.
* **Consequence, stated plainly:** a stop exit in a fast move
  fills *worse* than the stop, and can take many bars: the
  limit chases the market down one re-post at a time. The
  synthetic hammer frame in the test suite demonstrates this
  (exit_wait_bars 13, 2 reposts, fill far below the stop).
  That is the honest cost of refusing to cross the spread,
  and it is reported per fill — not smoothed away.
* **Sizing** is identical to the house harness: 1% of equity
  risked per trade on the hard-stop distance (stop distance
  from ATR at the signal bar), notional capped at 3x equity.
  Stops (2xATR hard, 3xATR chandelier trail), max hold and
  signal exits are each strategy's own `RiskConfig`, with only
  fee/slippage overridden by the cost model (`with_costs`).
* **One position at a time** per (strategy, coin); one pending
  order at a time. A pending entry blocks new signals; a
  pending exit blocks new exit evaluations (the trail does not
  update while an exit is pending).

## What the ALO model still assumes (limits)

* **A trade-through is assumed to fill the whole order.**
  A real post-only order behind a large queue at the same
  price may not fill on a touch. The haircut prices adverse
  selection, not queue position. The `entries filled/posted`
  and `exits filled/posted` counts in `BACKTEST.md` are the
  audit trail: if live maker fills ever run below these
  rates, the paper numbers overstate the edge.
* **No partial fills, no iceberg, no repricing before the
  window ends** (other than the exit re-post after a cancel).
* **1h bars only.** Intrabar stop/trailing behaviour is
  approximated from the bar's high/low (the house convention);
  the true intrabar path is unknown. A fill "on bar i" means
  the bar's range reached the limit at some unknown point
  inside the hour.

## The state file (`paper_state.json`)

One book per (strategy, coin): equity, open position, pending
entry, pending exit, stats counters, fills, and a
`last_processed_t` watermark. Schema version 1.

* **Idempotency.** Each daily run processes only bars with
  `t > last_processed_t`. Re-running on the same bars changes
  nothing: no new bars -> the run reports `changed: false` and
  the CLI does not rewrite the file (verified: identical md5
  across re-runs). Fills are additionally deduped by
  `strategy|coin|entry_t` on append.
* **Resume.** Positions and pending orders survive a JSON
  round-trip. Bar indices are re-derived from timestamps on
  load (`_resolve_indices`), so a cache rebuild can never
  silently shift a position; a stored timestamp missing from
  the cache raises instead of dropping the position.
* **Resume equivalence is tested:** a run split across two
  days (pending entry, then open position) produces exactly
  the same fills as one uninterrupted run
  (`test_resume_matches_uninterrupted`).
* **Warmup.** Indicators are computed on the full cache, so
  EMA(50)/ATR(14) are warm at the OOS start. Entries are
  additionally gated on the strategy's own WARMUP bar index.
* **OOS start.** The book starts flat at the first bar >=
  2026-12-07 14:00 UTC. Bars before that are warmup only;
  no trade entered before the OOS start is ever recorded.

## No-lookahead proof

* Indicators/signals are causal functions of bars <= t.
  The replay loop at bar `i` reads only signal columns at
  `i` (entry posting, known at bar `i`'s close), signal
  columns at `i-1` (signal exits), prices at `i`, and ATR at
  `i`. The earliest fill is bar `i+1` — the same bar as the
  house harness's earliest execution.
* `test_forward_graduation.py` proves it two ways: (1) signal
  columns computed on a truncated frame agree with the
  full-frame signals on the shared prefix (hammer); (2)
  replaying a truncated frame yields exactly the closed
  trades of the full replay whose exit falls inside the
  truncation.
* **Cross-checks:** the house side of `replicate_window`
  uses the house harness directly (batch-57 methodology).
  The ALO side agrees with it to within $354 (dow) and $1
  (hammer) of net on the same window — the stricter fill
  model moves the numbers by less than the noise between
  cost models, it does not rewrite them.

## Pandas-3 safety (CI: pandas 3 / numpy 2.5.5)

* Signal columns are coerced with an explicit
  `fillna(False)` then `.to_numpy(dtype=bool)` — never a
  string-vs-NaN comparison, never a bare boolean indexing
  of a nullable column.
* ATR values are guarded with explicit `pd.isna` /
  `np.isfinite` / `> 0` checks before sizing; a NaN ATR
  skips the entry instead of crashing or sizing on garbage.
* The suite passes with HOME pointed at an empty dir (no
  network, no repo data files in tests).
