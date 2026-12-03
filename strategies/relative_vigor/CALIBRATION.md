# Relative Vigor Index — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Smoothing | 10 bars | The canonical RVI smoothing window: SMA10 of (close − open) and of (high − low). |
| Signal line | 4-bar WMA, weights 1–4 | The standard RVI signal: a 4-bar weighted average, most recent bar heaviest. |
| Entry level filter | long only while RVI < 0, short only while RVI > 0 | The spec: trade the cross early, while vigor is still on the opposite side of zero; a cross after RVI has already crossed zero is late. |
| Exit | opposite RVI/signal cross, unfiltered | The spec: once in, any cross against the position closes it. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 20 | RVI needs 10 bars, signal needs 13; 20 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (smooth 10, signal 4)** | **3247** | **32.4%** | **-21714.49** | **0.58** | **14420.95** |
| Alt smooth=14 | 3284 | 33.4% | -22829.76 | 0.54 | 13210.77 |
| Alt signal=8 | 2297 | 31.2% | -17037.45 | 0.65 | 11605.37 |

Both alternates are still deep losers: longer smoothing
does not help (-$22,830, PF 0.54) and a slower signal line
only cuts the trade count by a third, still losing -$17,037
(PF 0.65). Neither was adopted — slowing the system down
does not fix a signal that is anti-predictive at this
horizon, and picking the "least bad" alternate would be
PnL-tuning a big loser.

## Spec decisions / ambiguities

1. **SMA smoothing, not Ehlers' 4-bar weighted numerator.**
   The spec says "(close − open) smoothed vs (high − low)
   smoothed over 10 bars", which is the StockCharts/Investopedia
   formulation: a 10-bar simple moving average of each range.
   Ehlers' original 4-bar weighted smoothing of the 4 most
   recent bars is a different (shorter-horizon) variant and
   was not used.
2. **Signal weights 1, 2, 3, 4.** The 4-bar WMA weights the
   most recent RVI value 4x the oldest. The helper
   generalises to weights 1..n for the sweep's 8-bar signal.
3. **Level filter on entries only.** A long entry needs the
   cross up *and* RVI < 0 on the crossing bar; a cross up
   while RVI > 0 is ignored for entries but still fires as a
   short exit.
4. **Zero-range denominator -> NaN.** If (high − low) sums
   to zero over the 10-bar window, RVI is NaN and no signal
   fires; no divide-by-zero is possible.
5. **RVI is bounded in principle, not in practice.** With
   (close − open) <= (high − low) bar by bar, |RVI| <= 1
   when ranges are positive; the level filter at zero is
   therefore the natural midpoint.

## What the exits actually did

Shipped run (3,247 trades): 2,679 trades ended on the
signal exit (the opposite RVI cross) and only 568 on the
harness stop / trail — the reverse of the other batch-54
strategies. Positions are flipped by the next cross almost
immediately: the median holding period is a handful of bars,
and each flip usually realises a small loss. The signal exit
is the story here: the RVI/signal cross fires so often that
the system never gets to hold a winner long enough for the
stop or trail to matter.

No bug fixes requiring re-runs, no PnL-selected tuning.
