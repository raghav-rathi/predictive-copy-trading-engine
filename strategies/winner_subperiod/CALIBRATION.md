# Calibration — winner_subperiod (batch 62)

## Question

The registry winners (`day_of_week_effect`, `hammer`) are net-positive
in-sample as a whole. Is that profit spread across the window, or is
it one lucky subperiod carrying nine months of nothing? A real edge
should show up in both halves of the sample, for each underlying
separately — not just pooled.

## Gate — pre-registered BEFORE any results were computed

PASS only if **BOTH halves are net-positive for EACH underlying**
(day_of_week_effect AND hammer, maker-haircut 9bp RT). Anything else
is FAIL. The combined book is reported for diagnosis but does not
gate: pooling must not be allowed to hide a dead leg. Thirds, monthly,
and rolling-60d are diagnostic context, fixed in design below, and
cannot rescue or sink the gate after the fact.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC excl. | Batch-62 fixed window; same start as batches 57–61, extended to today. |
| Trade set | Winners re-extracted exactly as in winner_placebo (BTC/ETH/HYPE 1h, cascade_filter_v2 configs, haircut 9bp RT primary; taker 11bp headline sensitivity only), funding off | Same book the other batch-62 diagnostic audits; NOT double-counted. |
| Assignment | By `exit_t` (PnL realisation) | A trade's profit belongs to when it closed; entry-time assignment would smear across boundaries. |
| Halves | Equal time slices: [Mar 14 22:00, Jul 28 18:00) and [Jul 28 18:00, Dec 11 14:00) UTC | Time-split, not trade-count split — a strategy that only traded early cannot pass on a thin second half. |
| Thirds | Equal time slices, boundaries Jun 13 11:20 and Sep 12 00:40 UTC | Finer grain to locate concentration. |
| Monthly | UTC calendar months Mar–Dec 2026 (Mar and Dec are partial: window starts Mar 14, ends Dec 11) | Human-readable regime view; partial months flagged, not annualised. |
| Rolling | Trailing-60-day net by exit_t, evaluated at each UTC midnight plus window end (273 points); trade counts iff T−60d < exit_t ≤ T | Shows whether "currently working" is true at each point, and how often the book was underwater on a 60d lookback. |
| Metrics per slice | Trades, win rate, net, gross, fees, PF, expectancy, share of book's total net | PF/expectancy per slice; Sharpe/max-DD only for the full-window headline (slice equity curves would need re-based capital — not fabricated). |

## Caveats (mandatory reading)

- **In-sample throughout.** Both halves were inside the data the
  winners were selected on; a PASS is a stability check, not
  out-of-sample validation. `selection_correction` (same batch)
  prices the selection itself.
- **Partial months.** March has ~17 days and December ~11 days of
  window; their nets are not comparable to full months and December
  in particular is a handful of trades.
- **Slice PFs are noisy.** ~40–120 trades per slice; a PF of 2 in one
  third and 0.67 in the next is within sampling noise for these
  trade counts. Read the pattern, not any single cell.

## What was NOT tuned

No boundary, assignment rule, rolling length, cost model, or gate
condition was chosen after seeing results. Underlyings, entries,
exits, risk configs, and sizing are untouched.
