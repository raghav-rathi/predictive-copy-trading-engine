# Volume Price Confirmation Indicator — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| VPC windows | VWMA(20) - SMA(20) | The spec: Dormeier's canonical 20-bar confirmation window. |
| VPR windows | VWMA(5) / SMA(5) | The spec: 5-bar short-term price ratio. |
| VM windows | SMA(volume, 5) / SMA(volume, 20) | The spec: 5-bar vs 20-bar volume multiplier. |
| Signal line | VWMA(VPCI, 5) | The spec: 5-bar volume-weighted average of VPCI. |
| Entry | VPCI crosses its signal line while VPCI has the trade's sign (> 0 long, < 0 short) | The spec: the cross plus the sign condition keeps the strategy from buying a cross that happens while volume still confirms distribution. |
| Exit | opposite VPCI/signal cross (no sign condition) | The spec: a position closes as soon as volume stops confirming its direction. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | VWMA(20) needs 20 bars, signal line 5 more; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (20 / 5)** | **1600** | **39.7%** | **-10847.25** | **0.71** | **9927.88** |
| Alt fast (10 / 3) | 2645 | 40.5% | -15142.42 | 0.68 | 15335.77 |
| Alt slow (40 / 10) | 916 | 37.9% | -6745.86 | 0.77 | 6330.15 |

The faster alternate is worse (-$15,142, PF 0.68): shorter
windows make VPCI cross its signal line even more often
(2,645 trades) and pay $5,408 more in fees. The slower
alternate is less bad (-$6,746, PF 0.77 on 916 trades) —
fewer crosses, fewer losses — but it is still a clear loser,
so it was NOT adopted: picking the slower windows after
seeing the numbers would be tuning to this window, and the
sweep's pattern (slower = less bad) again says the expected
value of each additional trade is negative. No window set
produces an edge.

## Spec decisions / ambiguities

1. **VWMA uses volume weights, SMA does not.** VWMA(n) =
   sum(close x volume, n) / sum(volume, n); the signal line
   is the same VWMA applied to the VPCI series itself, with
   the same volume weights.
2. **The sign condition applies to entries only.** Exits
   fire on the cross alone, so a long can exit while VPCI
   is still positive — that is the spec, and it is why
   signal exits dominate the exit mix.
3. **Column names keep the canonical 20/5 labels**
   (vwma_20, sma_20, vwma_5, sma_5, sma_v_5, sma_v_20) even
   though add_indicators accepts alternate window sizes for
   the sweep; the shipped defaults are 20/5.
4. **Crosses use the strict helpers** from strategies/base.py
   (crossed_above/below): VPCI must be strictly past its
   signal line with the prior bar at or below it.
5. **Constant volume makes VPCI exactly 0.** With flat
   volume VWMA == SMA, so VPC = 0 and VPCI = 0 — verified
   in the unit tests. The indicator only lives when volume
   varies, which real candles do.

## What the exits actually did

Shipped run (1,600 trades): 1,147 trades ended on the signal
exit (VPCI crossing back over its signal line) and only 453
on the harness stop / trail. The signal exit is fast because
VPCI and its signal line track each other closely — a cross
in one direction is usually followed by a cross back within
a few bars. The strategy is exit-dominated by its own
signal, which is the churn mechanism behind the -37.7%
combined MaxDD.

No bug fixes requiring re-runs, no PnL-selected tuning.
