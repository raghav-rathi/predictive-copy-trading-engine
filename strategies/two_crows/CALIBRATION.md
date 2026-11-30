# Upside-Gap Two Crows — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. The "gap" is an open above the prior close (required)

In Nison's equities context the gap is a price gap
between sessions. Crypto trades 24/7, so there is no
session gap; the shipped implementation reads the gap
as c2 opening above c1's close (open > prior close).
This is the closest faithful reading, and -- as the
diagnostic below shows -- it is also the leg that
kills the pattern on 1h crypto.

### 2. Body-size test uses the ATR at bar i

The brief does not say which bar's ATR sizes c1's body.
The shipped code uses the ATR at the pattern-completion
bar i. ATR(14) moves slowly, so using c1's own ATR
would change almost nothing; the choice is documented
for reproducibility.

## Diagnostic: leg-by-leg pass counts (why zero trades)

Each leg on its own fires often. The pattern dies on
the conjunction, and specifically on c2: a black candle
that opens above c1's close AND closes above c1's
close (c1 close < c2 close < c2 open) -- a black candle
sitting entirely above the prior close. Counts per coin
over the full window (6,256 bars BTC/ETH, 6,254 HYPE):

| Leg / conjunction | BTC | ETH | HYPE |
|---|---|---|---|
| c1 white, body >= 0.6 x ATR | 818 | 792 | 931 |
| c2 black + gap + holds (alone) | 1 | 3 | 11 |
| c1 white (any body) + c2 legs | 1 | 2 | 6 |
| c1 body >= 0.3 x ATR + c2 legs | 1 | 2 | 3 |
| c1 body >= 0.6 x ATR + c2 legs | 0 | 1 | 0 |
| + c3 legs | 0 | 0 | 1 |
| + c3 legs + uptrend (full pattern) | 0 | 0 | 0 |

The c2 conjunction is the binding constraint: 1, 3,
and 11 bars per coin in ~8.5 months. On 1h crypto the
next bar's open is essentially the prior close (no
session gaps), so a black candle that opens above the
prior close and then fades without ever trading below
it is nearly nonexistent -- after a strong white candle
the next candle either continues up (white) or gives
back below the prior close. The pattern as Nison wrote
it is a daily-chart, session-gap pattern; ported
literally to 24/7 hourly bars, its middle candle
almost never exists. Even dropping the body threshold
to 0.0 x ATR (any white c1 at all) leaves zero full
patterns on all three coins, and loosening it to 0.3
x ATR also leaves zero -- the body size is not the
problem, the c2 shape is.

## One-line verdict

- **Shipped (body 0.6 x ATR):** combined 0 trades,
  $0.00 net -- the pattern never completes on this
  window. This is a faithful implementation of a
  pattern that does not occur on 1h crypto, not a
  bug: the synthetic tests prove each leg fires and
  fails exactly as specified, and the leg counts above
  show the data, not the code, is empty.

## Audit

- **Lookahead audit:** no lookahead found. SMA(20)
  and ATR(14) use only bars through i; the pattern
  compares bars i-2, i-1, i only. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame truncated
  at j.
- **Source check:** the mechanism (white candle, black
  crow gapping up and holding, second crow opening
  inside the first and closing back into the white
  candle) matches Nison ch. 6; the open-above-prior-
  close reading of the gap is the brief's 24/7
  adaptation, documented above.
- **Tests:** 18/18 pass (`python3 -m unittest
  strategies.two_crows.test_two_crows`), including
  hand-built sequences that complete the pattern and
  fail each leg individually -- the zero-trade result
  is a data finding, verified against the leg counts.
- **No parameter was tuned to PnL.** The SMA (20),
  body multiplier (0.6), exits, and risk config are
  fixed from the brief. No variant was shipped: the
  0.3 x ATR and 0.0 x ATR body variants also produce
  zero entries, so there is nothing to tune toward.
