# Cascade Stand-Aside Overlay

Liquidation cascades are a **filter, not a signal**. This unit tests
ledger research-review finding #6 (repo-root `AGENTS.md`, 2026-12-06)
as a stand-aside overlay on the ledger's two registry winners,
`day_of_week_effect` (batch 49, +$5,064) and `hammer` (batch 52,
+$3,665): after a visible cascade, stand aside and pull maker
quotes — never enter.

## Mechanism

A **cascade bar** on 1h candles is one where all three hold at
once (thresholds fixed a priori — see `CALIBRATION.md`):

- bar range `(h − l) > 3 × ATR(14)`, and
- volume `> 2 × trailing-20-bar median volume`, and
- `|close − open| > 1.5 × ATR(14)`.

Direction is `sign(close − open)`. The overlay then suppresses
**new entries for the next 6 bars after a cascade bar**, both
directions, both coins:

- `long_entry  = underlying long_entry  AND NOT stand_aside`
- `short_entry = underlying short_entry AND NOT stand_aside`
- `long_exit` / `short_exit` — unchanged.

Existing positions keep their normal risk exits (2×ATR hard stop,
3×ATR chandelier trail, max hold, and the underlying's own signal
exits). The overlay never exits a position and never flips a side;
it can only veto an entry.

Harness note: a signal on bar `i` executes at bar `i+1`'s open, so
vetoing signals on the cascade bar and the 5 bars after it
suppresses executions on exactly the 6 bars after the cascade bar.

## Why this should (in theory) help

The review's finding #6: continuation after a visible cascade is
≈ 44% — worse than a coin flip — with signal value ≈ 1.2bp against
~10bp cost. Entering into the post-cascade hour is paying taker
fees to trade a slightly-negative-expectation continuation. The
counterpoint (QuantumFlow) is that big liquidations come in waves:
after a $1M+ force-close, the next hour is ~3× as likely to see
another $1M+ liquidation in that coin, same side — i.e. the
post-cascade tape is exactly where a second forced move can run
through a fresh entry's stop. Standing aside sidesteps both the
negative continuation edge and the second-wave risk.

## What this unit measures

`run_backtest.py` runs each registry winner **with and without**
the overlay over the batch-57 window (2026-03-14 → 2026-12-06),
each under the underlying's own `RiskConfig`, so the only
difference between a pair is the entry veto. It also reports
cascade-hour counts per coin and the measured 6-bar post-cascade
continuation rate — the empirical check on the review's ~44%
claim. Results in `BACKTEST.md`.

## Files

- `indicators.py` — cascade detection + `stand_aside` window,
  `cascade_counts()`, `continuation_rate()`.
- `signals.py` — `apply_overlay()` + `add_signals(df, underlying=...)`
  for `day_of_week_effect` / `hammer`.
- `risk.py` — re-exports each underlying's own `RiskConfig`
  unchanged; no new risk parameters.
- `run_backtest.py` — with/without backtests, cascade counts,
  continuation check, verdicts.
- `test_cascade_standaside.py` — 19 unit tests, no network.
- `BACKTEST.md` — real results. `CALIBRATION.md` — what was fixed
  a priori and what was not tuned.

## Sources

- Repo ledger research review 2026-12-06, finding #6 (repo-root
  `AGENTS.md`): "Liquidation cascades are a filter, not a signal:
  continuation after a visible cascade ≈ 44%, signal value ≈ 1.2bp
  vs ~10bp cost. Use cascades to stand aside and pull maker
  quotes, never to enter."
- Counterpoint: https://quantumflow.tech/learn/hyperliquid-whale-tracking/
  (big liquidations come in waves — after a $1M+ force-close, the
  next hour is ~3× as likely to see another $1M+ liquidation in
  that coin, same side).
