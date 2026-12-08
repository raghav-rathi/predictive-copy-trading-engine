# Forward Graduation — maker-execution paper for the graduated winners

Batch 57's execution A/B graduated two strategies to forward
paper — `day_of_week_effect` (+$6,667) and `hammer` (+$3,712),
the only two that stayed net-positive under the maker-with-
adverse-selection-haircut cost model (9bp round trip). The
`forward_paper` harness replays them under that cost model but
still executes every signal at the next bar's open, guaranteed
— a taker assumption wearing a maker cost model.

This package removes the assumption. Orders are simulated as
ALO (Add Liquidity Only / post-only) limits: a signal posts a
limit at the signal bar's close, and it fills only if a later
bar trades through that price within 6 bars, else it is
cancelled. Exits are mirrored the same way (a cancelled exit
is re-posted — a stop that fired stays fired — until it
fills). No signal logic is copied here: indicators, signals,
and risk configs are imported from the two strategies' own
modules, the cost model from `strategies/execution_ab`, and
`summarize_fills` from `strategies/forward_paper`.

## How to run it daily

From the repo root, every morning:

```bash
python3 strategies/forward_graduation/run_forward.py --as-of 2026-12-08
```

This replays fresh bars into `paper_state.json` (idempotent:
re-running on the same bars changes nothing) and prints
per-strategy and combined results plus any open positions.
Options: `--state PATH` (default
`strategies/forward_graduation/paper_state.json`),
`--oos-start` (default `2026-12-07T14:00:00Z`),
`--results-out PATH` (write the run summary as JSON).

Replication check (batch-59 window, house harness vs ALO):

```bash
python3 strategies/forward_graduation/run_forward.py --replicate \
    --results-out strategies/forward_graduation/replication_results.json
```

## What the replication shows — honest verdict

Batch-59 window [2026-03-14 22:00 UTC, 2026-12-08 14:00 UTC),
9bp maker-haircut, $10k/coin:

* **day_of_week_effect: house +$6,565.85 (228 trades, PF 1.61),
  ALO +$6,919.48 (227 trades, PF 1.63).** Graduation holds:
  the two extra days added one Monday long leg per coin
  (net −$101.57) and the stricter fill model *improves* the
  number (+$353.63 — limit fills at the signal close beat
  next-open fills).
* **hammer: house +$3,712.15 (119 trades, PF 1.59),
  ALO +$3,712.96 (114 trades, PF 1.58).** Graduation holds:
  the house number is identical to batch 57 to the cent (no
  hammer trade closed in the extension), and the ALO number
  matches it to within $1 on 5 fewer trades.
* The ALO model does not kill the edge on either strategy.
  Full tables in `BACKTEST.md`.

## What the first out-of-sample day shows — nothing yet, honestly

OOS slice from 2026-12-07 14:00 UTC: **24 bars per coin**,
144 bars processed, **0 fills**. One open position (hammer
HYPE long, entry $59.99, Dec 8 12:00 UTC, stop $58.25,
MTM −$49.02). The 4–8 week OOS clock starts today,
2026-12-08; judge the strategies on the weeks after this
one, not on 24 bars. Batch 58's forward-paper replay
overlapped the selection window — this slice does not.

## Files

- `maker_fill.py` — the ALO fill primitives (`trades_through`,
  `first_fill_bar`, fee/gross helpers, the 9bp cost model).
- `runner.py` — the ALO replay engine, the replication check
  (house harness vs ALO on one window), and the daily OOS
  state machine (`run_oos_step`, `load_state`/`save_state`).
- `run_forward.py` — the daily CLI (`--as-of`, `--replicate`,
  `--state`, `--oos-start`, `--results-out`).
- `test_forward_graduation.py` — 24 unit tests, synthetic data
  only, no network (incl. fill-window boundaries, cancelled
  entry/exit + re-post behaviour, warmup/NaN-ATR guards,
  no-lookahead prefix proofs, and state resume/idempotency).
- `paper_state.json` — the live paper book (6 books, equity,
  positions, pending orders, fills, watermark). Updated
  idempotently by daily runs.
- `replication_results.json` — machine-readable replication
  numbers (house vs ALO, per strategy and per coin).
- `BACKTEST.md` — the real results, with the graduation
  verdict and the OOS disclosure.
- `CALIBRATION.md` — cost model, ALO fill rules, state-file
  schema, no-lookahead proof, limitations.

## Sources

- Batch 57 execution A/B: `strategies/execution_ab/` (README,
  BACKTEST, CALIBRATION) — graduation under `maker_haircut`.
- Batch 58 forward paper: `strategies/forward_paper/` (README,
  BACKTEST, CALIBRATION) — the replay engine this package
  tightens, and the overlapping validation week.
- Zhai, D. (2026). *Public Trader Identity: Adverse Selection and
  Return Predictability.* https://arxiv.org/pdf/2608.04373v2.pdf —
  the 3bp/side haircut calibration.
- Repo ledger: repo-root `AGENTS.md` (fee math, winners registry,
  experiment #5).
