# Know Sure Thing (KST) Oscillator — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| ROC periods / weights | (10, 15, 20, 30) / (1, 2, 3, 4) | Pring's canonical KST: longer ROCs get heavier weights so the slow momentum dominates. |
| Signal line | 9-period SMA of KST | The textbook KST signal line. |
| Entry | KST crosses signal AND KST on the zero side (long < 0, short > 0) | The spec: trade the momentum turn from the oversold/overbought side, not a cross already deep in trend. |
| Exit | opposite KST/signal cross, no zero condition | The spec: once a trade is on, the cross is the whole exit thesis. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 50 | KST needs 30 bars, the signal SMA 9 more (first valid at bar 38); 50 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (ROCs 10/15/20/30, w 1/2/3/4, sig 9)** | **1732** | **28.2%** | **-12969.93** | **0.73** | **10293.72** |
| Alt (signal 14) | 1307 | 28.0% | -10098.22 | 0.76 | 8173.58 |
| Alt (ROCs 5/10/15/20) | 1741 | 28.3% | -14563.65 | 0.71 | 10630.00 |

All three configs lose $10k–$14.5k with 1,300–1,700 trades. A
longer signal line (14) trades less often and loses somewhat
less — mostly fee savings, not signal quality — while faster
ROCs lose more. The loss is structural (the cross whipsaws at
1h resolution), not a parameter accident. Neither alternate was
adopted: picking one on this window would be PnL-tuning a loser.

## Spec decisions / ambiguities

1. **Raw ROCs, not smoothed ROCs.** The textbook KST smooths each
   ROC (e.g. ROC(10) then a 10-bar SMA) before weighting; this
   spec uses the raw ROCs and lets the 9-bar signal SMA provide
   the only smoothing. That choice is documented here, not hidden.
2. **Zero-side condition on entries only.** Longs need KST < 0 at
   the cross-up bar, shorts need KST > 0 at the cross-down bar;
   exits ignore the zero line.
3. **Cross is strict.** A cross requires KST strictly above its
   signal on bar i and at or below it on bar i-1 (and the mirror
   for cross down). Equal values (e.g. a flat series) never cross.
4. **No re-entry while KST stays above its signal.** Entries are
   edge-based: one entry per crossing bar.

## What the exits actually did

Shipped run (1,732 trades): 1,153 trades ended on the signal exit
(the opposite KST cross) and 579 on the harness stop / trail. The
cross is the whole system — entries and exits are both cross-driven,
so the book turns over every few bars and the fee + slippage drag
($10,294) dominates the result. The stop fires on about a third of
trades, when a cross runs against the position fast enough to hit
2xATR before the next cross.

No bug fixes requiring re-runs, no PnL-selected tuning.
