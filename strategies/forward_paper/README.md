# Forward Paper — daily replay of the graduated registry winners

Batch 57's execution A/B graduated two strategies to forward
paper — `day_of_week_effect` (+$6,667) and `hammer` (+$3,712),
the only two that stayed net-positive under the maker-with-
adverse-selection-haircut cost model (9bp round trip). This
package replays them bar-by-bar on fresh bars, under that cost
model, and appends each completed paper fill to a JSON ledger.
No signal logic is copied here: both strategies' indicators,
signals, and risk configs are imported from their own modules,
and the cascade overlay (when requested) is imported from
`strategies/cascade_standaside`.

## How to run it daily

From the repo root, every morning for the week ending yesterday:

```bash
python3 strategies/forward_paper/run_forward.py \
    --as-of 2026-12-07 \
    --out strategies/forward_paper/forward_ledger.json
```

With the cascade stand-aside overlay (entries vetoed 6 bars
after a cascade bar — note batch 57 found it helps dow and hurts
hammer, so run both variants and compare, don't assume):

```bash
python3 strategies/forward_paper/run_forward.py \
    --as-of 2026-12-07 --cascade \
    --out strategies/forward_paper/forward_ledger_cascade.json
```

Options: `--window-days N` (default 7 — the window ends at
`--as-of` 23:00 UTC, capped at the last cached bar),
`--warmup-from YYYY-MM-DD` (default 2026-11-01; indicators need
≥60 warmup bars before the window), `--results-out PATH` (write
the run summary as JSON). Re-running the same `--as-of` is
idempotent: fills are deduped by strategy|coin|entry timestamp,
so the ledger never double-counts.

The CLI prints per-strategy and combined results (trades, win%,
net/gross/fees under the 9bp model, PF, expectancy, Sharpe,
maxDD), positions still open at the window end, and the ledger
totals. Open positions close in a later run and their fills are
appended then, dated with their entry.

## What the first forward week shows — honest verdict

Week of 2026-12-01 → 2026-12-07 (validation run,
`forward_week_results.json`, full tables in `BACKTEST.md`):

- **Combined: 7 trades, net +$1,017.75** (gross +$1,046.92,
  fees $29.17) on $60k of paper capital. day_of_week_effect
  +$1,161.23 on 4 trades; hammer −$143.48 on 3 trades.
- **Do not read anything into the plus sign.** This week overlaps
  the data both strategies were selected on (batch 57's window
  ran through Dec 6) — it is a harness validation, not fresh
  out-of-sample evidence. The first genuinely out-of-sample week
  starts Dec 7.
- **The week was thin, as expected.** dow fires at most 2
  legs/week/coin; hammer fired 3 times across 3 coins. Seven
  trades cannot validate or invalidate anything, and the
  Sharpe/PF figures (8.61 / 4.23 combined) are 7-day artifacts —
  ignore them.
- **The cascade overlay was a no-op this week**: 5 cascade bars
  across BTC/ETH, 0 on HYPE, and no entry signal fell inside any
  stand-aside window, so both variants print identical results.
- **What did validate:** the replay engine agrees exactly with
  the house backtest harness on all 12 (strategy, coin, variant)
  pairs; the 9bp haircut is charged on every fill; the ledger
  appends idempotently; the no-lookahead tests pass. The machinery
  is ready — now it needs 4–8 genuinely out-of-sample weeks.

## Files

- `harness.py` — the replay engine (bar-by-bar, no lookahead),
  window runner, summary stats, JSON ledger writer.
- `run_forward.py` — the daily CLI (`--as-of`, `--out`,
  `--cascade`, `--window-days`, `--warmup-from`, `--results-out`).
- `validate_week.py` — the Dec 1–7 validation driver (both
  variants + house-harness cross-check); writes
  `forward_week_results.json`.
- `test_forward_paper.py` — 14 unit tests, no network (incl.
  no-lookahead prefix proofs and the haircut-cost proof).
- `forward_week_results.json` — the Dec 1–7 validation numbers.
- `forward_week_ledger.json` / `forward_week_ledger_cascade.json`
  — the 7 paper fills from the validation week, per variant.
- `BACKTEST.md` — the real results, with the overlap disclosure.
- `CALIBRATION.md` — cost model, replay rules, limitations.

## Sources

- Batch 57 execution A/B: `strategies/execution_ab/` (README,
  BACKTEST, CALIBRATION) — graduation under `maker_haircut`.
- Zhai, D. (2026). *Public Trader Identity: Adverse Selection and
  Return Predictability.* https://arxiv.org/pdf/2608.04373v2.pdf —
  the 3bp/side haircut calibration.
- Repo ledger: repo-root `AGENTS.md` (fee math, winners registry,
  experiment #5).
