# Orchestrator

The orchestrator oversees the daily strategy-iteration loop for the
predictive copy trading engine. It keeps every experiment in a single
ledger — the repo-root `AGENTS.md` — and uses that history to plan the
next batch, so the engine improves from its own record instead of
repeating settled mistakes.

## What it does

- **Ledger** (`orchestrator/ledger.py`) — parses experiment records out
  of `AGENTS.md` and appends new ones. Each batch is a delimited block:

  ```
  <!-- experiment:start id=batch-57 -->
  batch: batch-57
  date: 2026-12-06
  commits: 50
  strategies: 8
  trades: 7809
  net_usd: -38150.17
  gross_usd: 8765.71
  fees_usd: 46915.87
  pf: 0.82
  winners: fourier_cycle, swing_index
  losers: williams_accumulation_distribution, arima_forecast
  verdict: Fee-story batch; two HYPE-driven winners.
  <!-- experiment:end -->
  ```

  New records are inserted before the `<!-- experiment:append -->`
  marker line in `AGENTS.md`. `summarize()` aggregates the ledger:
  total batches, total net PnL and trades, net-positive batch count,
  best/worst batch by net and by per-trade PnL, and per-strategy
  win/loss tallies.

- **Planner** (`orchestrator/plan.py`) — ranks candidate strategies for
  the next batch using rules grounded in this repo's history
  (batches 11–56, Hyperliquid 1h BTC/ETH/HYPE):
  - oscillator / crossover / churn families are penalized for every
    prior fee-only loss — their entries break even gross and fees do
    the killing;
  - calendar effects, candlestick reversals and funding-carry families
    are boosted — they produced the run's only genuine winners
    (`day_of_week_effect`, `hammer`);
  - mechanisms already shipped under the same or a near-identical slug
    are penalized; exact slugs already in the ledger or the repo are
    hard-excluded.
  - `pick_volume()` implements the varied-volume rule: the day's commit
    target stays in 25–90 and differs from each of the last three days'
    counts by at least 12.

## The daily loop it drives

1. **Research** — gather mechanism-level strategy candidates from
   genuine technical analysis, trading-competition writeups and public
   trader releases; record them in a `candidates.json` list of
   `{slug, family, mechanism}` dicts.
2. **Plan** — run the planner against the ledger to rank candidates,
   drop anything already shipped, and pick the day's volume target.
3. **Build** — implement the selected strategies (indicators, signals,
   risk/exits, unit tests, backtest on Hyperliquid candles), committing
   granularly to a dated feature branch.
4. **PR** — open a pull request containing all of the day's commits; no
   direct commits to `main`.
5. **CI** — the pull request must pass the CI pipeline (full test
   suite) before it can merge.
6. **Merge** — merge the PR into `main` once CI is green, so the day's
   commits land on the default branch.
7. **Record** — append the batch's results (commits, trades, net /
   gross / fees, PF, winners, losers, verdict) to the ledger in
   `AGENTS.md`, closing the loop for tomorrow's plan.

## CLI

Run from the repo root:

```bash
# Rank candidates and print the volume target for the next batch
python -m orchestrator.run plan --ledger AGENTS.md --candidates candidates.json

# Append a batch record to the ledger
python -m orchestrator.run record --ledger AGENTS.md --batch batch-57 \
    --date 2026-12-06 --commits 50 --strategies 8 --trades 7809 \
    --net -38150.17 --gross 8765.71 --fees 46915.87 --pf 0.82 \
    --winners "fourier_cycle,swing_index" \
    --losers "williams_accumulation_distribution,arima_forecast" \
    --verdict "Fee-story batch; two HYPE-driven winners."

# Print aggregate stats over every recorded batch
python -m orchestrator.run summary --ledger AGENTS.md
```

## Tests

```bash
python -m unittest discover -s orchestrator/tests -t .
```

Pure Python 3.12 stdlib — no third-party dependencies.
