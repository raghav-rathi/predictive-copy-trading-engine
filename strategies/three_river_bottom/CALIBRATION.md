# Three River Bottom — Calibration

Pattern-frequency and c1-threshold diagnostics on the same
Hyperliquid 1h data as BACKTEST.md (BTC/ETH/HYPE, pinned
batch-51 window 2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC,
6,256 bars BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR
stop, 3xATR trail, 120-bar max hold). The diagnostic re-runs
with `indicators.C1_BODY_ATR` changed — everything else stays
fixed. The shipped config was fixed from the pattern
definition before any backtest was run; the variants are
diagnostic only.

## Spec corrections / implementation notes

- **No spec correction was needed.** The brief was
  implementable exactly as written; no parameter was changed,
  relaxed, or re-interpreted for PnL reasons.
- **Deviation 1 — no gap requirement.** The classic pattern
  (Nison) has the second river gapping down below the first.
  Crypto trades 24/7 with no opens/gaps in the daily sense,
  so no gap condition is imposed. The c2-low-below-c1-low
  rule is the retained analogue: the low is probed lower
  without requiring a gap.
- **Clarification 1 — trend filter judged at c1.** "Close
  below SMA(20) (in a decline)" is judged at c1's bar
  (i-2), not at the completion bar i: the decline is what
  the pattern bottoms out of, and c3 is a strong white
  candle whose close may already be back above the average.
  Judging it at i would veto the strongest confirmations.
  Covered by `test_trend_filter_gates_entry` (pattern legs
  complete on a rising base, entry blocked).
- **Clarification 2 — ATR reference bar.** The c1 and c3
  body thresholds are judged against ATR(14) at the
  completion bar i (the only ATR the pattern's close can
  see), not each leg's own bar.
- **Clarification 3 — hammer body rule is redundant.** For
  a candle, range = body + lower shadow + upper shadow with
  upper shadow >= 0. `lower shadow >= 2 x body` implies
  `range >= 3 x body`, i.e. `body <= range/3 ≈ 0.333 x range
  < 0.35 x range`. So the `body <= 0.35 x range` leg can
  never be the binding constraint — any candle passing the
  shadow test passes the body test. It is kept because the
  brief states it; the shadow test does the work.
- **Clarification 4 — long_exit scope.** long_exit is set on
  every close-below-SMA(20) cross. The harness only consults
  long_exit while a long is open, so in effect it fires on
  the first cross after entry. A cross while flat is a no-op.
- **Clarification 5 — zero-range guard.** A zero-range bar
  (H == L) can never be c2: the `range > 0` guard excludes
  it. Flat bars are covered by `test_flat_bars_no_pattern`.

## Pattern frequency (diagnostic)

| Coin | Bars | c1 legs | c2 legs | c3 legs | Full patterns | Long entries |
|---|---|---|---|---|---|---|
| BTC | 6,256 | 67 (1.1%) | 691 (11.0%) | 1,717 (27.4%) | 0 | 0 |
| ETH | 6,256 | 80 (1.3%) | 734 (11.7%) | 1,656 (26.5%) | 1 | 1 |
| HYPE | 6,254 | 49 (0.8%) | 710 (11.4%) | 1,873 (30.0%) | 1 | 1 |
| **Combined** | **18,766** | **196** | **2,135** | **5,246** | **2** | **2** |

Pattern bars (UTC): ETH 2026-10-15 14:00, HYPE 2026-10-24
16:00. The c1 leg is the binding constraint (only ~1% of
bars are long black candles with a lower shadow at least as
long as the body); c2 hammers alone are ~11% of bars and c3
white candles ~28%. Requiring all three legs in sequence,
in a decline, makes the pattern a ~once-per-4-months-per-coin
event on 1h bars — rarer even than Three Black Crows (9 in
the batch-50 window).

## c1 body-threshold sensitivity

| c1 body threshold | Coin | Trades | Win% | Net $ | Fees |
|---|---|---|---|---|---|
| 0.35 x ATR | BTC | 1 | 0.0% | -$182.22 | $9.32 |
| 0.35 x ATR | ETH | 7 | 42.9% | -$431.88 | $52.54 |
| 0.35 x ATR | HYPE | 3 | 33.3% | -$178.08 | $18.46 |
| 0.35 x ATR | **Combined** | **11** | **36.4%** | **-$792.18** | **$80.32** |
| 0.50 x ATR (shipped) | BTC | 0 | — | $0.00 | $0.00 |
| 0.50 x ATR (shipped) | ETH | 1 | 100.0% | +$59.71 | $5.01 |
| 0.50 x ATR (shipped) | HYPE | 1 | 100.0% | +$16.55 | $5.57 |
| 0.50 x ATR (shipped) | **Combined** | **2** | **100.0%** | **+$76.26** | **$10.58** |
| 0.75 x ATR | BTC | 0 | — | $0.00 | $0.00 |
| 0.75 x ATR | ETH | 0 | — | $0.00 | $0.00 |
| 0.75 x ATR | HYPE | 1 | 100.0% | +$16.55 | $5.57 |
| 0.75 x ATR | **Combined** | **1** | **100.0%** | **+$16.55** | **$5.57** |

Loosening the c1 threshold to 0.35xATR finds 11 trades
instead of 2 — and they lose -$792.18. The shipped
config's +$76.26 on 2 trades is not evidence of edge; it
is what two coin flips look like. Tightening to 0.75xATR
leaves a single trade. No threshold produces a tradeable
sample.

## One-line verdict

- **Shipped (0.50xATR):** 2 trades, +$76.26 — too rare to
  matter, positive only by the luck of two draws.
- **Loosened (0.35xATR):** 11 trades, -$792.18 — loosening
  finds more losing trades, not edge. The c1 threshold is
  not the problem; the pattern itself does not pay on 1h
  crypto in this window.
- **Shipped decision:** keep the strict pattern as the
  registry config regardless. The diagnostic was not tuned
  toward, and no variant is tradeable.

## Audit

- **Lookahead audit:** no lookahead found. Every indicator
  column is a pure function of bars up to and including the
  current bar (shifts only look backward); the truncation
  test (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether computed
  on the full frame or on the frame truncated at j.
- **Source check:** the three-leg definition (long black
  candle with long lower shadow; hammer probing below its
  low; white candle closing above the hammer's close) and
  the decline filter match the cited Nison description. The
  classic pattern is defined on daily bars; this build
  applies it to 1h bars as briefed, with the gap requirement
  dropped for 24/7 crypto (Deviation 1 above).
- **Tests:** 22/22 pass (`python3 -m unittest
  strategies.three_river_bottom.test_three_river_bottom`).
- **No parameter was tuned to PnL.** c1 0.5xATR, c1 shadow
  1.0x body, hammer 0.35x range / 2x body, c3 0.3xATR, and
  SMA(20) are fixed from the brief before any backtest was
  run.
