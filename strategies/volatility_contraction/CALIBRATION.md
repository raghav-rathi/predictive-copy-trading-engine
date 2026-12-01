# Volatility Contraction Pattern — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 4xATR target, 240-bar max hold). The shipped
config was fixed from the brief before any backtest was
run; the variants below are diagnostic only.

## Spec corrections / adaptations

### 1. Swing highs/lows are confirmed with a 3-bar lag (required)

The textbook pattern is read off swing highs and lows,
but on a live bar a "swing high" is only knowable once
later bars fail to exceed it. The shipped code confirms
a swing at bar j only at bar j+3 (window h[j-3..j+3]).
Without the lag the detector would peek at future bars.
The cost is real: a base is only actionable 3 bars
after its last contraction low prints.

### 2. Pullbacks must hold (within 1%) above the rising 50 EMA

The brief's "base off a rising 50 EMA" is read as a
hard filter: a pullback low more than 1% below the
EMA50 invalidates the anchor. Minervini's trend
template is stricter still (price above the 50/150/200
averages, stacked); the 1% tolerance is the crypto
adaptation -- 1h pullbacks routinely pierce a rising
EMA50 by a hair, and a zero-tolerance hold would
leave almost no bases.

### 3. First pullback must be at least 1% deep

Without a floor, 1h noise wiggles qualify as
"pullbacks" and every micro-range becomes a base. The
1% floor is an implementation choice, not Minervini's
rule; it is what keeps the base count at 30 signals
instead of hundreds.

### 4. The brief's stop is a signal exit; the target is 4xATR

The harness only supports ATR-based hard stops, so
"stop below the base low" is long_exit on a close
below the frozen base low, with the house 2xATR hard
stop behind it. "Target 2x risk" is the harness ATR
target at 4xATR -- twice the 2xATR stop distance.

### 5. A pending base goes stale after 240 bars

A breakout long after the base formed is not a VCP
breakout. 240 bars (~10 days) is an implementation
choice; bases on 1h crypto form and resolve in days,
not the weeks of Minervini's daily charts.

## Diagnostic: parameter sensitivity

Varying ONE parameter at a time (combined figures;
shipped 0.8 ratio / 1.3x volume / 0.99 EMA hold in bold):

| Contraction ratio | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 0.7 | 27 | 25.9% | -$878.02 | 0.52 | $278.07 |
| **0.8 (shipped)** | **28** | **28.6%** | **-$867.74** | **0.52** | **$291.37** |
| 0.9 | 30 | 26.7% | -$1,063.44 | 0.47 | $304.05 |

| Breakout vol mult | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 1.0x | 33 | 30.3% | -$402.20 | 0.81 | $318.92 |
| **1.3x (shipped)** | **28** | **28.6%** | **-$867.74** | **0.52** | **$291.37** |
| 1.6x | 26 | 34.6% | -$591.56 | 0.62 | $267.16 |

| EMA hold | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 0.98 | 42 | 35.7% | -$536.44 | 0.78 | $420.42 |
| **0.99 (shipped)** | **28** | **28.6%** | **-$867.74** | **0.52** | **$291.37** |
| 1.00 | 12 | 33.3% | -$42.32 | 0.93 | $131.03 |

Every variant loses. Loosening the EMA hold to 0.98
adds 14 trades and halves the loss; tightening it to
1.00 (pullbacks must hold strictly above the EMA50)
cuts the sample to 12 trades and nearly breakevens
(-$42) -- but 12 trades is not a result, it is a
coin flip, and the direction of the response (stricter
= less bad) is the opposite of what a real edge would
need to show at scale. Nothing here justifies
re-tuning the shipped config: the pattern loses at
every setting, and the least-bad reading is the
thinnest sample.

## One-line verdict

- **Shipped (ratio 0.8 / vol 1.3x / EMA hold 0.99):**
  combined -$867.74 on 28 trades, PF 0.52, Sharpe
  -1.32 -- a loser on all three coins at every
  diagnostic setting. Do not ship a different
  parameter set on the strength of this diagnostic;
  the setup does not work on 1h crypto in this window.

## Audit

- **Lookahead audit:** no lookahead found. EMA(50),
  ATR(14) and vol_ma20 use only bars through i; swing
  highs/lows at bar j are only used from bar j+3, when
  their confirming bars have closed; the base state
  machine and the breakout test use only confirmed
  swings and bars through i. The truncation tests
  (`test_no_lookahead_truncation`,
  `test_no_lookahead_truncation_vcp_series`) confirm
  indicator and signal values at bar j are identical
  whether computed on the full frame or on the frame
  truncated at j -- including the breakout bar itself.
- **Source check:** the mechanism (rising-50-EMA
  uptrend, 2-3 successively shallower pullbacks with
  shrinking ATR, breakout above the last swing high
  on rising volume, stop at the last contraction low,
  target 2x risk) matches Minervini's VCP as
  described in the cited pattern write-ups; the
  3-bar swing lag, 1% EMA-hold tolerance, 1% minimum
  pullback depth and 240-bar staleness cap are the
  brief's crypto adaptations, documented above.
- **Tests:** 17/17 pass (`python3 -m pytest
  strategies/volatility_contraction/test_volatility_contraction.py -q`).
- **No parameter was tuned to PnL.** The EMA (50),
  contraction ratio (0.8), volume multiplier (1.3),
  exits, and risk config are fixed from the brief.
