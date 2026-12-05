# Roofing Filter — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| High-pass period | 48 bars | The spec: Ehlers' published roofing-filter cutoff — the two-pole HP removes cycles longer than ~48 bars (drift) and passes shorter ones. |
| High-pass form | two-pole, 0.707 factor | The spec: the 0.707 factor belongs to the two-pole form (the single-pole form omits it). Used as specified. |
| SuperSmoother period | 10 bars | The spec: Ehlers' published 10-bar SuperSmoother removes noise above the cycle band. |
| Input price | (H+L)/2 | Ehlers' published roofing-filter input (median price). |
| Entry / exit | Roof zero-cross, edge-based | The spec: long on the cross above 0, short on the cross below. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 120 | HP(48) + SuperSmoother(10) settle well inside 120 bars. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|
| **Shipped (HP 48 / SS 10)** | **1470** | **-5,128.03** | **0.91** | **9,696.60** |
| Alt A shorter HP (40 / 10) | 1616 | -7,857.87 | 0.86 | 10,351.78 |
| Alt B longer HP (56 / 10) | 1350 | -4,161.24 | 0.92 | 9,323.25 |

All three configs lose. The longer HP is least-bad (-$4,161 on
fewer trades) and the shorter HP is worst (-$7,858 on more
trades) — the direction is consistent with "fewer flips, less
churn", but nothing here turns positive, so no alternate was
adopted and the shipped config stays as specified a priori.

## Spec decisions / ambiguities

1. **The 0.707 factor is used as specified.** It belongs to
   the two-pole high-pass form; alpha1 = 0.0885135. A
   single-pole form (without 0.707) would give a different
   alpha1 and a different filter — the two-pole form is the
   one Ehlers publishes for the roofing filter.
2. **Missing price lags are filled with the first price.**
   At bars 0–1 the P[t-1]/P[t-2] lags do not exist; they are
   filled with P[0], which creates a small start-up transient
   (max |Roof| 1.34 on a linear ramp at the start, decaying to
   < 0.001 after bar 120). Warmup 120 covers it.
3. **Roof leads price on a clean cycle.** On a 48-bar sine the
   Roof leads price by 8 bars (correlation 0.998 at that
   shift) with zero crossings exactly 24 bars apart — the
   high-pass lead is a property of the filter, not a bug, and
   it is why the zero-cross fires before the price turn.
   (Unit-tested.)
4. **A linear trend produces (near-)zero Roof.** The
   high-pass is a second-difference filter, so a pure ramp has
   no cyclic component — the strategy is flat through trends
   and only trades curvature/oscillation. (Unit-tested.)
5. **Exits are the opposite entries.** Long exit = short-entry
   cross and short exit = long-entry cross, so the system is
   always in the market (modulo the harness stop/trail/max-hold
   exits). The harness exits at bar i+1 open and re-enters on
   the same bar's open.
6. **Entry is edge-based on the cross**, not on the level: the
   first bar Roof moves from <= 0 to > 0 (and the mirror). No
   re-entry while Roof stays above zero.

## What the exits actually did

Shipped run (1,470 trades): 881 trades ended on the harness
stop and 589 on the signal exit (opposite zero-cross) — the
highest signal-exit share of the three Ehlers strategies this
batch, because the zero-cross fires so often. Even so, the
signal exit does not save the strategy: both the stop-exited
and signal-exited trades are net-negative on BTC/ETH.

No bug fixes requiring re-runs, no PnL-selected tuning.
