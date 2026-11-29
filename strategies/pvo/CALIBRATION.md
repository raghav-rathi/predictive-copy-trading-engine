# Percentage Volume Oscillator (PVO) — Calibration

Entry-mode sensitivity on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-50 window
2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC, 6,232 bars
BTC/ETH, 6,230 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 48-bar max hold). The diagnostic re-runs
`add_signals(df, entry_mode=...)` -- everything else stays
fixed. The shipped config was fixed from the classic PVO
definition before any backtest was run; the variant is
diagnostic only.

## Entries: zero cross (shipped) vs signal-line cross

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF | Expectancy |
|---|---|---|---|---|---|---|---|
| Zero cross (shipped) | BTC | 490 | 42.2% | -$3,973 | -2.59 | 0.74 | -$8.11 |
| Zero cross (shipped) | ETH | 522 | 41.0% | -$4,500 | -3.57 | 0.70 | -$8.62 |
| Zero cross (shipped) | HYPE | 513 | 50.3% | +$1,293 | 0.87 | 1.07 | +$2.52 |
| Zero cross (shipped) | **Combined** | **1,525** | **44.5%** | **-$7,180** | **-1.92** | **0.86** | **-$4.71** |
| Signal-line cross | BTC | 894 | 39.4% | -$7,390 | -5.99 | 0.61 | -$8.27 |
| Signal-line cross | ETH | 957 | 43.3% | -$4,764 | -2.74 | 0.81 | -$4.98 |
| Signal-line cross | HYPE | 882 | 47.2% | -$2,172 | -0.99 | 0.92 | -$2.46 |
| Signal-line cross | **Combined** | **2,733** | **43.2%** | **-$14,326** | — | — | — |

## One-line verdict

- **Zero cross (shipped):** combined -$7,180 on 1,525
  trades -- a loser, but the less-bad variant.
- **Signal-line cross:** combined -$14,326 on 2,733
  trades -- nearly double the loss for 1,208 more trades.
  PVO hugs its signal line, so signal-line crosses fire
  far more often (2,733 vs 1,525 trades) with no better
  win rate (43.2% vs 44.5%). HYPE flips from +$1,293 to
  -$2,172, so the variant kills the one green coin too.
  Fees rise to $16,159 from $9,965.
- **Shipped decision:** keep zero-cross entries as the
  registry config regardless. The diagnostic confirms the
  shipped entry rule is the better of the two, but both
  lose -- this is a verdict on the idea, not a tuning
  exercise. Do not ship the signal-line entry variant.

## Spec corrections found during implementation

1. **Signal line cannot be a naive `ema(PVO, 9)`.**
   PVO is NaN for its first 25 bars (EMA26 warmup), and
   pandas' `adjust=False` ewm propagates a NaN seed
   forward indefinitely -- verified empirically: `ewm`
   over a series with 25 leading NaNs returns all-NaN,
   even after valid values appear. A naive signal line
   would therefore be all-NaN and every signal-line exit
   would silently never fire. Fix (documented in
   indicators.py): compute EMA(9) over the PVO series
   from its first valid value onward (NaN prefix dropped,
   result reindexed). This is the standard 9-period EMA of
   PVO once PVO is defined; the hand-computed test
   (`test_signal_line_hand_computed`) pins it. No effect
   on traded bars: WARMUP is 30 bars and the signal line
   is fully defined from bar 33.
2. **No other corrections.** The zero-cross entries, the
   signal-line exits, the EMA periods (12/26/9), and the
   house risk parameters were all implementable exactly as
   specified. The EMA26 == 0 guard (PVO = 0 there) was
   implemented as specified and is covered by
   `test_zero_volume_guard`.

## Audit

- **Lookahead audit:** no lookahead found. All EMAs are
  causal (adjust=False, min_periods=n); crosses compare
  bar i against bar i-1 only; the signal line uses only
  PVO values through bar i. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the PVO formula, the 12/26/9 periods,
  and the zero-cross / signal-line-cross conventions match
  the cited Investopedia definition. The classic PVO
  framing is about volume momentum confirming price
  trends; nothing in the source promises the zero cross
  alone is a standalone entry trigger on 1h crypto.
- **Tests:** 16/16 pass (`python3 -m unittest
  strategies.pvo.test_pvo`).
- **No parameter was tuned to PnL.** Periods, entry/exit
  rules, and risk parameters are fixed from the classic
  definition and the house standard before any backtest.
