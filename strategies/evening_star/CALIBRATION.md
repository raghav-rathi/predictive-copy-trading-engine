# Evening Star — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. No gap requirement (required)

The textbook pattern wants c2 to gap above c1's close.
Crypto trades 24/7, so gaps are rare and the brief drops
the gap, keeping only "c2 opens above c1's close". This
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

The star high is set on the pattern bar itself.
`short_exit` requires a cross above a level that was
already in force on the prior bar, and is blocked on any
bar where the resistance was just (re)set, so an entry
and an exit never coincide.

## Diagnostic: body-multiplier sensitivity

Varying the ONE key parameter, the body multiplier
(combined figures; shipped 0.5 x ATR in bold):

| Body multiplier | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 0.40 x ATR | 86 | 23.3% | -$2,637.76 | 0.42 | $571.67 |
| **0.50 x ATR (shipped)** | **72** | **26.4%** | **-$1,453.24** | **0.61** | **$499.62** |
| 0.60 x ATR | 61 | 32.8% | -$869.09 | 0.71 | $420.93 |

The response is monotonic in the expected direction --
stricter bodies mean fewer, cleaner patterns and a
smaller loss -- but it never crosses zero: even the
tightest setting loses -$869 on 61 trades. Loosening
to 0.4 adds 14 trades and nearly doubles the loss. The
pattern loses at every setting, so nothing here
justifies re-tuning the shipped 0.5: it is the brief's
value, and the 0.6 reading (-$869) is still a loser.
Do not ship a different multiplier on the strength of
this diagnostic.

## One-line verdict

- **Shipped (body 0.5 x ATR):** combined -$1,453.24 on
  72 trades, PF 0.61, Sharpe -1.58 -- a loser at every
  body-multiplier setting, with 50 of 72 trades ending
  on the hard stop and all three coins negative. The
  Evening Star does not pay on 1h crypto in this
  window.

## Audit

- **Lookahead audit:** no lookahead found. EMA(50)
  and ATR(14) use only bars through i; the pattern
  compares bars i-2, i-1, i only; the star-high column
  is set on the pattern bar and forward-filled. The
  truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on
  the frame truncated at j.
- **Source check:** the mechanism (long green / small
  star above c1's close / long red past the midpoint,
  uptrend filter, star high as invalidation) matches
  the cited Bulkowski / StockCharts definition; the
  dropped gap requirement is the brief's crypto
  adaptation, documented above.
- **Tests:** 18/18 pass (`python3 -m unittest
  strategies.evening_star.test_evening_star`; pytest is
  not installed in this environment, so unittest is the
  runner used).
- **No parameter was tuned to PnL.** The EMA (50),
  body multiplier (0.5), exits, and risk config are
  fixed from the brief.
