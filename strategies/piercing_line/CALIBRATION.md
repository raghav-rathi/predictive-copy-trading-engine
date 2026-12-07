# Bullish Piercing Line — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-58 window
2026-03-14 22:00 UTC → 2026-12-07 14:00 UTC, 6,424 bars
BTC/ETH, 6,422 HYPE; taker costs, 1.5xATR stop, 24-bar
max hold). The shipped config was fixed from the brief
before any backtest was run; the checks below are
diagnostic only.

## Spec corrections / adaptations

### 1. No confirmation bar, by design

Unlike the hammer (which requires next-bar confirmation),
the piercing line's second bar IS the confirmation: the
gap down and the reclaim above the midpoint happen on the
same bar. The signal therefore fires on bar i and executes
at bar i+1's open. There is no third-bar confirmation in
the textbook definition and none was added.

### 2. No pattern exit

There is no textbook exit for a piercing line other than
the stop. The shipped exits are the 1.5xATR hard stop and
the 24-bar time exit only (2 stops, 3 time exits in the
backtest). No trailing stop and no target were added: both
would be extra parameters chosen after seeing the data.

### 3. ATR filter uses the prior bar's ATR

The range test (range >= 0.5x ATR(14)) uses ATR(14)
through the prior bar's close, i.e. the ATR value known
when the prior bar closed. Using the current bar's ATR
would let the current bar's own range inflate the
threshold it is tested against; the prior-bar value is
the no-lookahead choice.

## Diagnostic: the pattern is too rare to evaluate

Signal counts on the batch-58 window (post-warmup, all
signals became trades):

| Coin | Signals | Trades | Net $ (taker) |
|---|---|---|---|
| BTC | 1 | 1 | +$26.58 |
| ETH | 1 | 1 | -$18.12 |
| HYPE | 3 | 3 | +$280.09 |
| **Combined** | **5** | **5** | **+$288.55** |

Five signals in 19,270 bars is a rate of 0.026% of bars,
about one signal per 3,854 bars (~5 months of 1h bars per
coin). For comparison the hammer fired 116 times on a
shorter window in the same program. The piercing line's
double condition -- open below the prior low AND close
above the prior body midpoint -- is what strangles it:
most gap-down reclaims close below the midpoint, and most
midpoint reclaims never gapped down first. Each half of
the definition is common; the conjunction is not.

Because n=5, no sensitivity variant is worth running:
changing a threshold would move the trade count by one or
two and the net by hundreds of dollars per trade, which
is noise, not signal. The diagnostic conclusion is that
the shipped definition cannot be evaluated as a program
at 1h on this window, whatever its per-trade average says.

## One-line verdict

- **Shipped (body >= 0.5x range, range >= 0.5x ATR(14),
  1.5xATR stop, 24-bar max hold):** combined +$288.55
  taker / +$296.90 maker on 5 trades, PF 2.11/2.16, gross
  +89.5bp/trade -- net positive, but n=5 makes every
  aggregate meaningless and the pattern fires once per
  ~5 months per coin. Documented negative on frequency;
  do not graduate, do not loosen to chase frequency.

## Audit

- **Lookahead audit:** no lookahead found. ATR(14) uses
  only bars through i-1 for the range test; the prior-bar
  tests use bar i-1 only and the current-bar tests use
  bar i's own open/close only. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame truncated
  at j.
- **Source check:** the mechanism (long red body with
  body >= 0.5x range, gap down below the prior low,
  close above the midpoint of the prior body and above
  the current open) matches Nison and Bulkowski; the
  range >= 0.5x ATR(14) filter, the 1.5xATR stop, and
  the 24-bar time exit are the brief's fixed config,
  not tuning.
- **Tests:** 19/19 pass (`python3 -m unittest discover
  -s strategies/piercing_line -t .`).
- **No parameter was tuned to PnL.** The body fraction
  (0.5), range/ATR fraction (0.5), stop (1.5xATR), and
  max hold (24 bars) are fixed from the brief.
