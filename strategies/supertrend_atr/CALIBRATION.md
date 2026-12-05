# Supertrend (ATR) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| ATR period | 10 | The spec (Seban's original): a 10-period ATR. |
| Multiplier | 3.0 | The spec: the canonical Supertrend multiplier. |
| HL2 | (H + L) / 2 | The spec: the band is centred on the typical price. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | ATR(10) + band ratchet + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|
| **Shipped (mult 3.0)** | **484** | **-1,580.12** | **0.93** | **3,649.69** |
| Alt A tighter (mult 2.0) | 777 | -128.01 | 1.00 | 5,990.13 |
| Alt B wider (mult 4.0) | 312 | +2,806.62 | 1.20 | 2,622.31 |

The wider band trades a third less often, pays $1,027 less in
fees, and turns the result positive (+$2,807, PF 1.20): fewer
whipsaw flips, longer holds, and the 2xATR stop stops sitting
so far inside the band. The tighter band is pure churn (777
trades, $5,990 in fees, still negative). The multiplier is
clearly the load-bearing knob here — but it was fixed at the
canonical 3.0 a priori, so neither alternate was adopted.

## Spec decisions / ambiguities

1. **Flip checked against the current bar's final band.**
   The spec says "close below final lower → down-state" without
   saying current vs previous bar. This implementation ratchets
   the bands for bar i first, then checks bar i's close against
   the bar-i band (the TradingView / Seban reading). The
   shared `strategies.base.supertrend` helper instead checks
   against the previous bar's band; this strategy implements
   its own loop per the spec and the two can differ by one bar
   on sharp moves.
2. **Initial state** is set from the close vs the midline
   (HL2) on the first bar with a valid ATR: at or above the
   midline → up-state, below → down-state. No entry can fire
   on that bar (entries need a flip from the opposite state).
3. **Bands reset on flip.** On a flip bar the inactive band
   takes its basic value (the ratchet restarts from there);
   the next bar's ratchet then builds from the reset value.
4. **Entry is edge-based on the flip only.** There is no
   re-entry while the state persists — one trade per flip.

## What the exits actually did

Shipped run (484 trades): 477 trades ended on the harness stop
and only 7 on the signal flip. The 2xATR stop is inside the
3xATR band by construction, so the stop almost always fires
first; the flip exit is unreachable in practice. The exit mix
is a property of the shipped risk layer interacting with the
band width, not a bug in the signal code.

No bug fixes requiring re-runs, no PnL-selected tuning.
