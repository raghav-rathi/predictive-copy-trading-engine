# Morning Star — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. No gap requirement (required)

The textbook pattern wants c2 to gap below c1's close.
Crypto trades 24/7, so gaps are rare and the brief drops
the gap, keeping only "c2 opens below c1's close". This
is a genuine adaptation, not a tweak: with a strict gap
requirement the pattern would almost never fire on 1h
crypto.

### 2. Body-size tests use the ATR at bar i

The brief does not say which bar's ATR sizes the bodies.
The shipped code uses the ATR at the pattern-completion
bar i for all three candles. ATR(14) moves slowly, so
using each candle's own ATR would change almost nothing;
the choice is documented for reproducibility.

### 3. Exit cannot fire on the entry bar

The star low is set on the pattern bar itself.
`long_exit` requires a cross below a level that was
already in force on the prior bar, and is blocked on any
bar where the support was just (re)set, so an entry and
an exit never coincide.

## Diagnostic: body-multiplier sensitivity

Varying the ONE key parameter, the body multiplier
(combined figures; shipped 0.5 x ATR in bold):

| Body multiplier | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 0.40 x ATR | 84 | 31.0% | -$1,177.16 | 0.73 | $581.90 |
| **0.50 x ATR (shipped)** | **81** | **32.1%** | **-$760.08** | **0.81** | **$574.62** |
| 0.60 x ATR | 67 | 32.8% | -$333.51 | 0.90 | $507.42 |

The response is monotonic in the expected direction --
stricter bodies mean fewer, cleaner patterns and a
smaller loss -- but it never crosses zero: even the
tightest setting loses -$334 on 67 trades. Loosening
to 0.4 adds 3 trades and nearly doubles the loss. The
pattern loses at every setting, so nothing here
justifies re-tuning the shipped 0.5: it is the brief's
value, and the 0.6 reading (-$334) is still a loser.
Do not ship a different multiplier on the strength of
this diagnostic.

## One-line verdict

- **Shipped (body 0.5 x ATR):** combined -$760.08 on
  81 trades, PF 0.81, Sharpe -0.68 -- a loser at every
  body-multiplier setting, with 60 of 81 trades ending
  on the hard stop. The Morning Star does not pay on
  1h crypto in this window.

## Audit

- **Lookahead audit:** no lookahead found. EMA(50)
  and ATR(14) use only bars through i; the pattern
  compares bars i-2, i-1, i only; the star-low column is
  set on the pattern bar and forward-filled. The
  truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on
  the frame truncated at j.
- **Source check:** the mechanism (long red / small
  star below c1's close / long green past the midpoint,
  downtrend filter, star low as invalidation) matches
  the cited Bulkowski / StockCharts definition; the
  dropped gap requirement is the brief's crypto
  adaptation, documented above.
- **Tests:** 18/18 pass (`python3 -m unittest
  strategies.morning_star.test_morning_star`; pytest is
  not installed in this environment, so unittest is the
  runner used).
- **No parameter was tuned to PnL.** The EMA (50),
  body multiplier (0.5), exits, and risk config are
  fixed from the brief.
