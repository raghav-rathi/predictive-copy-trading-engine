# Volume Price Trend (Granville) — Calibration

Diagnostics on the same Hyperliquid 1h data as BACKTEST.md
(BTC/ETH/HYPE, pinned batch-50 window 2026-03-14 22:00 UTC →
2026-11-29 14:00 UTC, 6,232 bars BTC/ETH, 6,230 HYPE; same
costs/sizing, 2xATR stop, 3xATR trail, 48-bar max hold).
The sweeps re-run `add_signals(df, ...)` — everything else
stays fixed. The shipped config was fixed from the
specification before any backtest was run; these variants are
diagnostic only.

## Signal-line sensitivity

| Variant | Coin | Trades | Win% | Net $ | PF | Expectancy |
|---|---|---|---|---|---|---|
| EMA(9) signal (shipped) | BTC | 785 | 22.8% | -$7,248 | 0.58 | -$9.23 |
| EMA(9) signal (shipped) | ETH | 747 | 24.0% | -$5,461 | 0.70 | -$7.31 |
| EMA(9) signal (shipped) | HYPE | 809 | 26.7% | -$3,152 | 0.86 | -$3.90 |
| EMA(9) signal (shipped) | **Combined** | **2,341** | **24.5%** | **-$15,862** | **0.73** | **-$6.78** |
| Zero line (no signal EMA) | BTC | 36 | 27.8% | -$424 | 0.66 | -$11.78 |
| Zero line (no signal EMA) | ETH | 37 | 24.3% | +$235 | 1.17 | +$6.34 |
| Zero line (no signal EMA) | HYPE | 0 | — | $0 | — | — |
| Zero line (no signal EMA) | **Combined** | **73** | **26.0%** | **-$190** | **—** | **-$2.60** |
| EMA(21) signal | BTC | 473 | 22.4% | -$5,562 | 0.59 | -$11.76 |
| EMA(21) signal | ETH | 393 | 27.5% | -$2,158 | 0.84 | -$5.49 |
| EMA(21) signal | HYPE | 465 | 26.2% | +$24 | 1.00 | +$0.05 |
| EMA(21) signal | **Combined** | **1,331** | **25.3%** | **-$7,696** | **—** | **-$5.78** |
| EMA(5) signal | BTC | 1,231 | 22.4% | -$8,774 | 0.54 | -$7.13 |
| EMA(5) signal | ETH | 1,170 | 24.7% | -$7,567 | 0.63 | -$6.47 |
| EMA(5) signal | HYPE | 1,187 | 28.3% | -$5,371 | 0.78 | -$4.52 |
| EMA(5) signal | **Combined** | **3,588** | **25.1%** | **-$21,712** | **—** | **-$6.05** |

## One-line verdict

- **EMA(9) signal (shipped):** combined -$15,862 on 2,341
  trades — the worst of the EMA variants in dollars, the
  second-worst per trade. A churn machine: VPT crosses a
  9-bar EMA constantly on 1h bars.
- **Zero line:** combined -$190 on 73 trades — near
  breakeven, but only because it barely trades. HYPE
  produces ZERO trades: its VPT never crosses zero in the
  whole window (it stays on one side of zero throughout),
  which shows how arbitrary the zero level is for a
  cumulative, unbounded indicator on a trending coin.
- **EMA(21):** combined -$7,696 on 1,331 trades — loses
  less than EMA(9) purely by trading less; per-trade
  expectancy (-$5.78) is barely better than shipped
  (-$6.78), and BTC is worse per trade (-$11.76).
- **EMA(5):** combined -$21,712 on 3,588 trades — the
  fastest signal is the worst, confirming the pattern:
  shorter signal EMAs = more crosses = more losses.
- **Shipped decision:** keep EMA(9) as the registry config
  regardless. No variant finds edge — the zero-line
  "improvement" is 73 trades of noise around breakeven,
  and EMA(21) only loses less by trading less. Do not
  ship a different signal length on the strength of this
  sweep; the honest conclusion is that VPT crosses have
  no edge on 1h crypto in this window.

## Spec corrections found during implementation

- **None to the mechanism.** VPT, EMA(9), and the cross
  entries/exits are implemented exactly as specified.
- **Implementation note (not a correction):** `add_signals`
  recomputes the signal EMA from `df["vpt"]` with its own
  `signal_n` argument instead of reading the
  `df["vpt_signal"]` column, so a calibration sweep over
  signal length only needs `add_signals(df, signal_n=...)`.
  With the default 9 the two are identical.
- **Test note:** the independent loop-EMA helper in
  `test_vpt.py` initially seeded from the mean of the first
  9 values; pandas `ewm(adjust=False)` seeds recursively
  from x[0]. The test helper was corrected to match pandas;
  the indicator itself was never changed.

## Audit

- **Lookahead audit:** no lookahead found. Each VPT term
  uses only the current and previous close and the current
  volume; the EMA is causal smoothing; crosses compare
  only current and previous bars. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the VPT definition (cumulative volume
  times percentage price change) and the signal-line cross
  usage match the cited Investopedia/Granville description.
- **Tests:** 14/14 pass (`python3 -m unittest
  strategies.vpt.test_vpt`).
- **No parameter was tuned to PnL.** VPT, EMA(9), and the
  risk config are fixed from the specification.
