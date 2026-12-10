# Portfolio Overlay — do risk overlays help the winners' book?

Batch 61 robustness unit. Combines the two registry winners
(`day_of_week_effect`, `hammer`) into one 6-book portfolio
(2 strategies × BTC/ETH/HYPE, $10k/book, $60k total, maker-haircut
cost model 9bp RT) and tests two pre-registered risk overlays
against the equal-weight baseline:

- **(a) Baseline** — equal $10k/book; daily return = mean of the
  6 book daily equity returns. This combined book is batch 61's
  counted book (`results.json: baseline`, trade-frame aggregates).
- **(b) Inverse-vol** — weekly-rebalanced weights ∝ 1/(trailing
  30d coin volatility), renormalized over the 6 books.
- **(c) Drawdown throttle** — halve exposure when prior-day
  drawdown exceeds 10%, restore when it recovers under 5%
  (no lookahead).

Overlays act at the daily-return scaling level (the harness sizes
each book independently; per-trade sizing does not re-scale —
documented approximation in `CALIBRATION.md`).

## Gate

Fixed before running: a variant passes only if maxDD improves
**>= 20% relative** vs baseline **and** net retains **>= 80%**.

## Result (honest summary)

- **Gate: FAIL — neither overlay helps.** Baseline daily:
  net **+$10,537.79** on $60k, Sharpe **2.62**, maxDD **−3.12%**,
  worst week −1.56%.
- **Inverse-vol makes it worse on every axis:** net +$9,489.20
  (90.0% retention), Sharpe 2.38, maxDD **−3.39%** (8.9% *worse*).
  It systematically underweights HYPE (avg weight 0.116 vs 1/6)
  and overweights BTC (0.217) — but the ETH books carry the
  profit and BTC hammer is the weakest leg, so vol-weighting
  tilts away from where the (in-sample) edge is.
- **Throttle never triggers:** baseline maxDD is −3.12%, nowhere
  near the 10% trigger; 0/270 days throttled, results identical
  to baseline. A 10% throttle on a book that draws down 3% is
  insurance against a regime this window never visited — it can
  neither pass nor be falsified here.
- **Diversification is real, though:** dow vs hammer daily-return
  correlation is only **+0.12**, which is why combined maxDD
  (−3.12% daily / −3.37% hourly) is shallower than either
  underlying alone (−5.15% / −3.85% hourly). The overlay that
  works is simply holding both.
- Full tables and verdict in `BACKTEST.md`.

## Files

- `risk.py` — haircut-model RiskConfigs for both underlyings.
- `overlay.py` — daily equity/returns, inverse-vol weights,
  throttle state machine, portfolio metrics, gate (pure functions).
- `run_portfolio_overlay.py` — runs the 6 books, builds variants,
  writes `results.json` (baseline counted book + daily metrics).
- `test_portfolio_overlay.py` — 15 unit tests, synthetic, no cache.
- `BACKTEST.md` — real numbers. `CALIBRATION.md` — gate/design
  fixed a priori.

## Sources

- Repo ledger `AGENTS.md`: winners registry, haircut graduation
  model.
- `strategies/cascade_filter_v2/` (batch 60): the books combined
  here ("none" variant, extended window).
- `strategies/cost_breakeven/` (this batch): per-coin expectancy
  split that explains the inverse-vol result.
