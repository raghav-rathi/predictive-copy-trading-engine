# Separating Lines — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variant
below is diagnostic only.

## Spec corrections found during implementation

### 1. The same-open rule needs a tolerance (adaptation, required)

Nison's pattern needs the two candles to open at exactly
the same price. On daily bars with overnight sessions
that happens: each day opens fresh. On 1h crypto bars
the open of bar i is (nearly) the close of bar i-1, so
an exact repeat open would need c1 to close exactly at
its own open -- a zero-body bar -- which contradicts the
c1 body >= 0.3 x ATR rule. The shipped rule therefore
allows |c2 open - c1 open| <= 0.1 x ATR(14). This is a
tolerance on the definition, not a different pattern:
the two lines still separate from (practically) the
same point.

### 2. The tolerance is NOT the binding constraint (structural finding)

Even with the tolerance, the pattern completed exactly
twice in 18,766 bars (both bullish, both on the same
bar, 2026-11-03 16:00 UTC, on BTC and ETH -- one
correlated gap event; both trades stopped out). The
leg-by-leg pass rates show why:

| Coin | Black-c1 bars (body >= 0.3 ATR) | Of those, same-open passes | White-c1 bars | Of those, same-open passes |
|---|---|---|---|---|
| BTC | 1,753 | 1 | 1,732 | 0 |
| ETH | 1,656 | 1 | 1,668 | 0 |
| HYPE | 1,875 | 1 | 1,879 | 0 |

The arithmetic is structural. On continuous bars,
c2's open is (nearly) c1's close, so

    |c2 open - c1 open| ~= |c1 close - c1 open| = c1 body >= 0.3 x ATR

while the tolerance allows only 0.1 x ATR. The
same-open rule can therefore pass only when the
inter-bar gap -- the difference between c2's open and
c1's close -- nearly exactly offsets c1's body, i.e.
when the market gapped by ~0.3+ ATR in the opposite
direction of c1's move, inside a single hour. That
happened once per coin in 6,256 bars. Widening the
tolerance does not fix this: it is the pattern's
definition colliding with continuous trading, not a
calibration issue.

## Diagnostic: wider open tolerance (0.1 -> 0.2 x ATR)

| Variant | Coin | Completions | Trades | Win% | Net $ |
|---|---|---|---|---|---|
| Shipped (tol 0.1 ATR) | BTC | 1 | 1 | 0% | -$111 |
| Shipped (tol 0.1 ATR) | ETH | 1 | 1 | 0% | -$108 |
| Shipped (tol 0.1 ATR) | HYPE | 0 | 0 | -- | $0 |
| Shipped (tol 0.1 ATR) | **Combined** | **2** | **2** | **0%** | **-$219** |
| Wide tol (0.2 ATR) | BTC | 1 | 1 | 0% | -$111 |
| Wide tol (0.2 ATR) | ETH | 1 | 1 | 0% | -$108 |
| Wide tol (0.2 ATR) | HYPE | 0 | 0 | -- | $0 |
| Wide tol (0.2 ATR) | **Combined** | **2** | **2** | **0%** | **-$219** |

Doubling the tolerance changes nothing at all: same 2
completions, same 2 trades, same net. The gap-offset
arithmetic above explains why -- a 0.2 x ATR tolerance
is still below the ~0.3 x ATR minimum body, so the
rule still only passes on the same rare gap events.
To make the pattern fire at any meaningful rate on 1h
crypto the tolerance would have to exceed ~0.3 x ATR,
at which point the two opens are no longer "the same"
in any sense Nison would recognise -- that would be a
different pattern, not a calibration of this one. The
shipped 0.1 x ATR tolerance stands, and the strategy
as specified is effectively untestable on 1h bars: 2
trades cannot evaluate a continuation hypothesis.

## One-line verdict

- **Shipped (tol 0.1 ATR):** combined -$218.83 on
  2 trades, PF 0.00 -- a non-result: two stopped-out
  trades from a single correlated gap event.
- **Wide tol (0.2 ATR):** identical -- the tolerance
  is not the binding constraint. Do not widen it
  expecting more signal; there is nothing here to
  tune toward on this timeframe.

## Audit

- **Lookahead audit:** no lookahead found. Indicators
  use only bars <= i (one-bar shifts of o/c, Wilder
  ATR, SMA(20)); signals compare each bar's own
  columns. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame truncated
  at j.
- **Source check:** the mechanism (opposite-colour
  second candle from the same open, closing past that
  open, with the trend) matches Nison ch. 7, p. 147;
  the 0.1 x ATR tolerance is the documented 24/7
  adaptation above.
- **Tests:** 20/20 pass (`python3 -m unittest
  strategies.separating_lines.test_separating_lines`),
  including hand-checked ATR(14)/SMA(20) values for
  both the bullish and bearish completions.
- **Runner cross-check:**
  `strategies/separating_lines/run_backtest.py` on the
  batch-51 window reproduces the BACKTEST.md table
  exactly.
- **No parameter was tuned to PnL.** The body
  threshold (0.3 x ATR), the open tolerance (0.1 x
  ATR), the SMA(20) filter, and the risk config are
  fixed from the brief.
