# Calibration — forward_paper

## Cost model: maker with adverse-selection haircut (9bp round trip)

Every paper fill is charged `fee_rate=0.015%` + `slippage_rate=
0.03%` per side, applied to entry + exit notionals — the
`maker_haircut` model from `strategies/execution_ab/cost_models.py`
(imported, not re-implemented). Round trip: 2 × (0.015% + 0.03%)
= **9bp**. This is the graduation model from batch 57: the two
strategies graduated only because they stayed net-positive under
it (+$6,667 dow / +$3,712 hammer on the batch-57 window).

Why the haircut, not the naive 3bp maker model: a resting maker
order is adversely selected against informed flow. The 3bp/side
slippage is calibrated from Zhai (2026): top-ventile ("toxic")
wallets' aggressive orders show ~+3.11bp 10-second markouts after
controls. See `strategies/execution_ab/CALIBRATION.md` for the
full justification and the 2bp sensitivity variant (7bp round
trip). The forward harness does NOT run the sensitivity variant —
the graduation bar is the 9bp model, and the ledger records the
model name and round-trip bp on every fill so the cost basis is
auditable later.

What the model does NOT include: funding (off, same as every
batch 11–57 record), queue-position / fill-probability effects
(a post-only order may simply not fill — the harness assumes it
does), and any maker rebate above the 0.015% base fee. The 9bp
figure is a cost assumption, not a measured fill record.

## Replay rules

- **Warmup**: indicators computed on bars from 2026-11-01
  (720 bars before the window). EMA(50) and ATR(14) are warm at
  the window start; the paper book starts flat on Dec 1.
- **Execution**: a signal on bar `i` executes at bar `i+1`'s
  open — the house convention. Risk exits (2xATR hard stop,
  3xATR chandelier trail, max hold, the strategy's own signal
  exit) are checked intrabar against bar `i`'s high/low and take
  priority over signal exits, in that order.
- **Sizing**: 1% of equity risked per trade on the hard-stop
  distance, notional capped at 3x equity — each strategy's own
  `RiskConfig`, with only fee/slippage overridden by the cost
  model (`with_costs`).
- **One position at a time** per (strategy, coin); flat between
  trades. A position opened before the window cannot exist (the
  book starts flat); a position still open at the window end is
  reported as open, NOT counted as a fill, and closes in a later
  run.
- **Cascade overlay** (`--cascade`): imported from
  `strategies/cascade_standaside` — a cascade bar is range >
  3xATR(14) AND volume > 2x trailing-20-bar median AND
  |close−open| > 1.5xATR(14); new entries are vetoed on the
  cascade bar and the 5 bars after it. Existing positions keep
  their normal exits. The overlay never exits a position.

## No-lookahead proof

- Indicators/signals are causal functions of bars ≤ t
  (EMA/ATR/windowed medians/shifted shapes). The replay loop at
  bar `i` reads only signal columns at `i-1` and prices at `i`.
- `test_forward_paper.py` proves it two ways: (1) signal columns
  computed on a truncated frame agree with the full-frame signals
  on the shared prefix (both strategies + overlay); (2) replaying
  a truncated frame yields exactly the closed trades of the full
  replay whose exit falls inside the truncation. A 14-test suite,
  no network, green via `python3 -m unittest discover -s
  strategies/forward_paper -t .`.
- **Cross-check**: the replay engine agrees exactly with the
  house harness (`strategies/backtest.py run_backtest`) on all 12
  (strategy, coin, cascade-variant) pairs in the validation week
  — same trade count, same net to the cent. Any future divergence
  between the two engines is a bug in one of them; the house
  harness is the reference.

## Limitations

- **One week, seven trades.** Nothing in `BACKTEST.md` is
  statistically meaningful; Sharpe/PF over 158 bars are reported
  and explicitly discounted there.
- **Overlap.** The validation week overlaps the selection window
  (see the disclosure at the top of `BACKTEST.md`). The first
  genuinely out-of-sample week starts 2026-12-07.
- **Maker fills are assumed, not simulated.** No queue model, no
  partial fills, no fill-probability haircut. If real maker fills
  run worse than the 3bp/side haircut, forward results will
  overstate the edge. The 2bp sensitivity variant in
  `execution_ab` bounds one side of that uncertainty; the fill
  itself is unmodelled.
- **1h bars only.** Intrabar stop/trailing behaviour is
  approximated from the bar's high/low (the house convention);
  the true intrabar path is unknown.
- **Cache dependence.** The harness reads the local candle cache
  (`data/candles/{BTC,ETH,HYPE}_1h.csv`); a stale or gappy cache
  silently shortens the window. The run prints bars replayed —
  check it is 158/coin for a full 7-day window.
