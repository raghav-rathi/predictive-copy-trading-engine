# Triple Exponential Moving Average (TEMA) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| TEMAs | (21, 50, 100) | The canonical fast/slow/trend triple, ported from the EMA-crossover lineage (9/21/50 scaled up for TEMA's faster response). |
| Entry | fast crosses slow AND close on the trend side of TEMA(100) | The spec: the trend filter vetoes counter-trend crosses. |
| Exit | opposite fast/slow cross, no filter | The spec: once a trade is on, the cross is the whole exit thesis. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 320 | Nested EMAs compound: TEMA(n) is first valid at bar 3n-3, so TEMA(100) needs 297 bars; 320 gives margin and covers the masked first cross. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (21, 50, 100)** | **500** | **33.4%** | **-1706.06** | **0.93** | **3839.22** |
| Alt (14, 30, 50) | 922 | 32.8% | -3271.85 | 0.91 | 6805.70 |
| Alt (34, 55, 100) | 453 | 34.9% | +1356.61 | 1.06 | 3346.18 |

The faster alternate trades nearly twice as often and loses more
(fee drag dominates); the slower alternate is slightly profitable
(+$1,357, PF 1.06) on fewer trades, but that is within noise of
the shipped scratch result — a slower cross trades less often and
pays less in fees, which is most of the difference. Neither was
adopted: picking one on this window would be PnL-tuning a
no-edge configuration.

## Spec decisions / ambiguities

1. **Filter on entries only.** The TEMA(100) filter applies to
   entries; exits are the bare opposite cross. A long exits on a
   fast/slow cross down even while the close is still above
   TEMA(100).
2. **Cross is strict.** A cross requires fast strictly above slow
   on bar i and at or below slow on bar i-1 (and the mirror for
   cross down). Equal TEMAs (e.g. a flat series) never cross.
3. **TEMAs use adjust=False, min_periods=n** (as in
   strategies/base.py ema). Nested levels compound the warmup:
   TEMA(21) is first valid at bar 60, TEMA(50) at 147, TEMA(100)
   at 297; no entry can fire before the trend TEMA exists.
4. **The first cross can be masked.** If fast is already above
   slow when TEMA(50) first becomes valid, no cross fires — the
   cross "happened" during the NaN warmup. Warmup 320 bars means
   the harness ignores this region anyway.
5. **No re-entry while fast stays above slow.** Entries are
   edge-based: one entry per crossing bar.

## What the exits actually did

Shipped run (500 trades): 383 trades ended on the harness stop /
trail and only 117 on the signal exit (the opposite TEMA cross).
The cross is a slow exit — by the time TEMA(21) crosses back,
price has usually already hit the 2xATR stop. The stop-heavy mix
is the story of this strategy: entries are roughly breakeven, and
the exit timing decides the small loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
