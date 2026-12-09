# Maker Pullback to Session VWAP

A pullback-to-VWAP limit-entry strategy on 1h bars, **maker-first
by design** — the ledger allows new 1h indicator strategies only
when the expected per-trade edge clears the honest cost hurdle,
so this one is built around maker execution from the start rather
than having maker costs bolted on afterwards.

## Mechanism

- **Trend filter:** close above/below EMA(50).
- **Setup:** a bar that wicks to the session VWAP (typical price
  × volume, reset daily at 00:00 UTC) and closes back on the
  trend side of it — long: `close > EMA(50)`, `close > VWAP`,
  `low <= VWAP`; short mirrored. The close-side condition keeps
  the limit passive: a buy limit posted above the current price
  would cross the market, not rest as a maker order.
- **Entry:** limit order posted at VWAP at the setup bar's close,
  valid 6 bars. It fills **only on trade-through** — a long fills
  when a later bar's low is *strictly* below the limit
  (`low < limit`), a short when a bar's high is *strictly* above
  it. A bar that merely touches the limit does not fill.
- **Exits:** maker limits at 2× ATR(14) target / 1× ATR(14) stop
  from the fill price, whichever the bar trades through first
  (stop wins ties); 24-bar max hold, exit at that bar's open.
- **Sizing:** fixed $10,000 notional per trade, one position per
  coin at a time, one live order at a time.

## Why trade-through, not touch

StratMill's limit-order note
(https://stratmill.com/blog/your-limit-order-didnt-fill/) shows
touch-fill backtests print Sharpe ~2.14 where trade-through gives
~0.77 — assuming a fill whenever price touches your limit assumes
you were first in the queue at that price, which you usually were
not. Albers et al. (arXiv 2502.18625) show maker fills carry
negative drift — adverse selection is real, so the primary cost
model books a 0.03%/side haircut on top of the 0.015% maker fee
(9bp round trip). The touch-fill mode exists in the engine only
as a falsification check.

## Cost models

| Model | Per side | Round trip | Role |
|---|---|---|---|
| `haircut` | 0.015% fee + 0.03% haircut | 9bp | **Primary** |
| `taker` | 0.045% fee + 0.01% slippage | 11bp | Sensitivity + gate hurdle |
| `naive` | 0.015% fee | 3bp | Sensitivity (shows what the haircut carries) |

## Gate

Fixed before running (see `CALIBRATION.md`): under the haircut
model PF > 1.2 **and** ≥ 50 trades **and** expectancy > 15bp/trade
at taker costs.

## Result (honest summary)

- **Gate: FAIL on all three legs that matter.** Combined
  (trade-through, haircut): 1,221 trades, PF **0.84**, net
  **−$12,426.03**, expectancy **−10.2bp**; at taker costs
  expectancy **−12.2bp**. Only the trade-count leg passes.
- **It loses before fees.** Combined gross is **−$1,438.33** —
  the entries have no edge even at zero cost, and even the naive
  3bp model loses −$5,100.90 (PF 0.93). This is not a fee story.
- **Why:** a 2:1 target/stop needs a ~33% target-hit rate to
  break even gross; the strategy hits its target on 376 of 1,221
  trades (**30.8%**), with 812 stops and 33 max-holds. The
  pullback-to-VWAP retest is a slightly losing proposition on 1h
  crypto bars — the dip through VWAP more often keeps going than
  reverses to +2 ATR.
- **Falsification check is vacuous at 1h granularity:** touch and
  trade-through give *identical* results — zero bars in the
  19,414-bar dataset have a low exactly equal to VWAP, so no
  touch-only fill ever occurs. The StratMill inflation mechanism
  cannot be tested this way on float 1h data; the failure is on
  the merits, not a fill artefact. A tick-level test would be
  needed to separate the two.
- Full tables in `BACKTEST.md`.

## Files

- `indicators.py` — EMA(50), ATR(14), session VWAP
  (`strategies.base.anchored_vwap`).
- `signals.py` — `long_setup` / `short_setup` (touch-and-hold).
- `engine.py` — the limit-order simulation (`run_engine`),
  per-model costs, fill-rate counters.
- `risk.py` — fixed rules + the three cost models.
- `run_maker_pullback.py` — both fill modes × 3 coins, gate
  check, writes `results.json`.
- `test_maker_pullback.py` — 27 unit tests, no network, no file
  reads.
- `BACKTEST.md` — real results. `CALIBRATION.md` — what was
  fixed a priori and what was not tuned.

## Sources

- StratMill, "Your limit order didn't fill":
  https://stratmill.com/blog/your-limit-order-didnt-fill/
  (touch-fill backtests inflate Sharpe ~2.14 → ~0.77).
- Albers et al., "Adverse selection in market making",
  arXiv 2502.18625 — maker fills carry negative drift; the
  9bp haircut model books it as 0.03%/side.
- Repo ledger research review 2026-12-06, findings #1, #5, #6
  (repo-root `AGENTS.md`): maker execution is the largest lever;
  new 1h strategies must clear the honest cost hurdle.
