# Stick Sandwich — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. Matching closes are a tolerance, not equality (required)

The textbook pattern has c3 closing exactly at c1's
close. On 1h crypto closes are effectively continuous,
so exact equality has probability ~0 and the pattern
would never fire. The shipped implementation reads
"matching" as |c3 close - c1 close| <= 0.1 x ATR(14),
per the brief. This is a genuine adaptation, not a
tweak: without it there is no strategy to test.

### 2. Body-size test uses the ATR at bar i

The brief does not say which bar's ATR sizes c1's body.
The shipped code uses the ATR at the pattern-completion
bar i (the same ATR the match test uses). ATR(14) moves
slowly, so using c1's own ATR would change almost
nothing; the choice is documented for reproducibility.

### 3. Exit cannot fire on the entry bar

The support level is set on the pattern bar itself.
`long_exit` requires a cross below a support level that
was already in force on the prior bar, and is blocked
on any bar where the support was just (re)set, so an
entry and an exit never coincide. Without this guard a
c3 close a hair below c1's close could exit the trade
on the bar it entered.

## Diagnostic: match-tolerance sensitivity

Varying the ONE key parameter, the match tolerance
(combined figures; shipped 0.1 x ATR in bold):

| Match tolerance | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 0.05 x ATR | 8 | 37.5% | +$198.03 | 1.79 | $54.69 |
| **0.10 x ATR (shipped)** | **27** | **22.2%** | **+$620.49** | **1.79** | **$176.18** |
| 0.20 x ATR | 65 | 30.8% | +$1,147.27 | 1.62 | $414.83 |
| 0.30 x ATR | 87 | 28.7% | +$225.82 | 1.10 | $578.54 |

The tolerance is the whole strategy: halving it to
0.05 leaves 8 trades, doubling it to 0.2 more than
doubles the trade count (27 -> 65) and the net
(+$620 -> +$1,147), but loosening further to 0.3
collapses the net back to +$226 on 87 trades -- the
extra "matches" at 0.3 are not matches at all, they
are ordinary black candles. The response is
non-monotonic and the sample is tiny (27 shipped
trades), so nothing here justifies re-tuning the
shipped 0.1: it is the brief's value, and the 0.2
reading (+$1,147) is one coin-flip away from the 0.3
reading (+$226). Do not ship a different tolerance on
the strength of this diagnostic.

## One-line verdict

- **Shipped (match 0.1 x ATR):** combined +$620.49 on
  27 trades, PF 1.79, Sharpe 1.01 -- net positive, but
  on 27 trades with a 22.2% win rate: a handful of
  large winners carrying 21 losers. That is exactly
  what a small-sample fluke looks like; treat it as
  "not a loser" rather than "an edge".

## Audit

- **Lookahead audit:** no lookahead found. SMA(20)
  and ATR(14) use only bars through i; the pattern
  compares bars i-2, i-1, i only; the support column is
  set on the pattern bar and forward-filled. The
  truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on
  the frame truncated at j.
- **Source check:** the mechanism (black / white past
  the midpoint / black closing at the first close,
  matched close as support) matches the cited
  pattern write-up; the 0.1 x ATR match tolerance is
  the brief's crypto adaptation, documented above.
- **Tests:** 17/17 pass (`python3 -m unittest
  strategies.stick_sandwich.test_stick_sandwich`).
- **No parameter was tuned to PnL.** The SMA (20),
  body multiplier (0.5), match tolerance (0.1), exits,
  and risk config are fixed from the brief.
