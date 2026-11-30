# Breakaway Pattern — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variant
below is diagnostic only.

## Spec corrections found during implementation

### 1. The gap is an open-below-prior-close (adaptation, required)

Nison's breakaway is a daily-bar pattern: c2 "gaps down"
below c1, i.e. the new session opens below the prior
session's close, leaving a price gap. On 24/7 1h crypto
there are no sessions and no true gaps -- the open of
bar i is normally the close of bar i-1 (exactly so on
48.5% of BTC bars, 42.0% of ETH, 28.8% of HYPE in this
window; the rest differ by a small aggregation gap,
median $1.00 on BTC). The shipped rule reads the gap as
c2 open < c1 close: the market opened the new bar below
where the last one closed. That is the same price action
in continuous trading, and it is the only reading under
which the pattern can fire at all on 1h bars. Nothing
else in the pattern is changed.

### 2. ATR evaluated at the completing bar (choice, documented)

All body-vs-ATR thresholds (c1 >= 0.8 x ATR, c5 >= 0.6 x
ATR) use atr14 at the completing bar i, not each
candle's own ATR. ATR(14) moves slowly (in the
hand-checked test sequence it drifts from 10.0 to 9.10
over the five candles), so the two readings differ by
pennies of body threshold; the completing-bar reading
keeps the rule a pure function of the 5-candle window
plus atr14[i].

## Diagnostic: looser c5 body (0.6 -> 0.4 x ATR)

The c5 body rule is the pattern's last gate -- the
reversal candle must be strong. Loosening it to 0.4 x
ATR:

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF |
|---|---|---|---|---|---|---|
| Shipped (c5 >= 0.6 ATR) | BTC | 2 | 100% | +$134 | 1.39 | inf |
| Shipped (c5 >= 0.6 ATR) | ETH | 1 | 100% | +$32 | 1.02 | inf |
| Shipped (c5 >= 0.6 ATR) | HYPE | 2 | 100% | +$104 | 1.45 | inf |
| Shipped (c5 >= 0.6 ATR) | **Combined** | **5** | **100%** | **+$271** | **2.05** | **inf** |
| Loose c5 (>= 0.4 ATR) | BTC | 2 | 100% | +$134 | 1.39 | inf |
| Loose c5 (>= 0.4 ATR) | ETH | 3 | 66.7% | -$51 | -0.52 | 0.52 |
| Loose c5 (>= 0.4 ATR) | HYPE | 2 | 100% | +$104 | 1.45 | inf |
| Loose c5 (>= 0.4 ATR) | **Combined** | **7** | **85.7%** | **+$187** | **1.17** | **2.73** |

Loosening c5 adds exactly two trades, both on ETH (one
win, one loss), that net -$83 between them and cut
combined net by $84. The shipped 0.6 x ATR gate
stands -- not because 5 wins prove anything (see
below), but because the looser variant demonstrably
adds nothing: two extra trades for -$83. No parameter
was tuned to PnL: 0.6 was the brief's value, fixed
before the backtest.

## Rarity: 5 completions in 18,766 bars

The pattern completed 5 times across the three coins
(BTC 2 bearish, ETH 1 bearish, HYPE 2 bullish) -- about
one completion per 3,750 bars. That is the expected
price of a 5-candle conjunction with four body-size
gates and a trend filter, and it matches the brief's
expectation of a rare pattern (batch 50's
three_black_crows managed 9 trades; this one manages
5). All 5 trades won and all 5 exited on the SMA(20)
signal, none on the stop. A 5-for-5 record at a 50%
coin flip has probability 1/32 -- unimpressive once
you account for the dozens of strategies in the batch
being scored the same way. Treat the +$270.55 as a
non-result with a positive sign, not an edge: the
sample is far too small to distinguish skill from
luck, and the per-trade expectancy (+$54.11) rests on
5 observations.

## One-line verdict

- **Shipped (c5 >= 0.6 ATR):** combined +$270.55 on
  5 trades, PF inf -- a non-result: positive, but five
  trades cannot support any claim.
- **Loose c5 (>= 0.4 ATR):** combined +$186.87 on
  7 trades -- the two extra trades (one win, one loss)
  net -$83. Do not loosen the c5 gate.

## Audit

- **Lookahead audit:** no lookahead found. Indicators
  use only bars <= i (shifts of o/h/l/c, Wilder ATR,
  SMA(20)); signals compare each bar's own columns.
  The truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on
  the frame truncated at j.
- **Source check:** the mechanism (four grinding
  candles with two small slowing ones, then a strong
  reversal candle closing back into the gap zone, with
  a trend filter) matches Nison ch. 8; the gap reading
  is the documented 24/7 adaptation above.
- **Tests:** 20/20 pass (`python3 -m unittest
  strategies.breakaway_pattern.test_breakaway_pattern`),
  including hand-checked ATR(14)/SMA(20) values for
  both the bullish and bearish completions.
- **Runner cross-check:** `strategies/breakaway_pattern/run_backtest.py`
  on the batch-51 window reproduces the BACKTEST.md
  table exactly.
- **No parameter was tuned to PnL.** The body
  thresholds (0.8 / 0.6 x ATR, 0.5 x c1 body), the
  SMA(20) filter, and the risk config are fixed from
  the brief.
