# EMA Crossover with Trend Filter — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| EMAs | (9, 21, 50) | The canonical fast/slow/ trend triple: 9/21 for the trigger cross, 50 for the trend filter (Murphy lineage). |
| Entry | fast crosses slow AND close on the trend side of EMA(50) | The spec: the trend filter vetoes counter-trend crosses. |
| Exit | opposite fast/slow cross, no filter | The spec: once a trade is on, the cross is the whole exit thesis; waiting for the trend line too would let reversals run. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | EMA(50) needs 50 bars; 60 gives margin and covers the masked first cross. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (9, 21, 50)** | **690** | **32.3%** | **-185.12** | **0.99** | **5698.11** |
| Alt (12, 26, 50) | 592 | 34.6% | +726.88 | 1.03 | 4978.46 |
| Alt (9, 21, 100) | 529 | 32.1% | +1550.20 | 1.07 | 4552.09 |

Both alternates are slightly profitable, but the amounts
(+$727 and +$1,550 on ~600 and ~530 trades, PF 1.03–1.07)
are within noise of the shipped scratch result — a slower
trigger cross or a slower trend filter trades less often and
pays less in fees, which is most of the difference. Neither
was adopted: picking one on this window would be PnL-tuning
a no-edge configuration.

## Spec decisions / ambiguities

1. **Filter on entries only.** The EMA(50) filter applies to
   entries; exits are the bare opposite cross. A long exits on
   a fast/slow cross down even while the close is still above
   EMA(50).
2. **Cross is strict.** A cross requires fast strictly above
   slow on bar i and at or below slow on bar i-1 (and the
   mirror for cross down). Equal EMAs (e.g. a flat series) never
   cross.
3. **EMAs use adjust=False, min_periods=n** (as in
   strategies/base.py ema). EMA(9) is NaN until 9 bars, EMA(21)
   until 21, EMA(50) until 50; no entry can fire before the
   trend EMA exists.
4. **The first cross can be masked.** If fast is already above
   slow when EMA(21) first becomes valid, no cross fires —
   the cross "happened" during the NaN warmup. Warmup 60 bars
   means the harness ignores this region anyway.
5. **No re-entry while fast stays above slow.** Entries are
   edge-based: one entry per crossing bar.

## What the exits actually did

Shipped run (690 trades): 546 trades ended on the harness stop
/ trail and only 144 on the signal exit (the opposite cross).
The cross is a slow exit — by the time fast crosses back,
price has usually already hit the 2xATR stop. The stop-heavy
mix is the story of this strategy: entries are roughly
breakeven, and the exit timing decides the small loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
