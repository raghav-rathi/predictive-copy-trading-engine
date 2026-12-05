# MESA Adaptive Moving Average — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Fast limit / slow limit | 0.5 / 0.05 | The spec: Ehlers' published limits — alpha lives in [0.05, 0.5]. |
| Input price | (H+L)/2 | Ehlers' default MAMA input (median price). |
| Smoothing | WMA-4 (4/3/2/1) | Ehlers' published pre-smoothing. |
| Hilbert taps | (0.0962, 0.5769, -0.5769, -0.0962) at lags 0/2/4/6 | Ehlers' published FIR coefficients. |
| Detrender scale | 0.075*Period[1] + 0.54 | Ehlers' published period-adaptive scaling. |
| Period estimate | homodyne, clamped [6, 50], rate-limited [0.67x, 1.5x], smoothed 0.2/0.8 | Ehlers' published recurrence. |
| Phase | atan2(Q2, I2), degrees | The spec; Ehlers' EasyLanguage uses degrees (TradeStation ArcTangent returns degrees). |
| DeltaPhase floor | 1 degree | The spec: Ehlers' published floor. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 120 | Hilbert chain needs ~7 bars; 120 covers the period-estimate ramp-up (period starts at 0 and takes ~50 bars to settle into [6, 50]). |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|
| **Shipped (0.5 / 0.05)** | **676** | **+1,550.88** | **1.05** | **5,659.99** |
| Alt A faster (0.6 / 0.03) | 736 | -644.08 | 0.98 | 5,835.81 |
| Alt B slower (0.4 / 0.08) | 658 | -981.73 | 0.97 | 5,469.31 |

Both alternates flip the result negative, which says the
shipped limits sit on a knife-edge, not on a robust plateau:
moving either limit by 0.02–0.1 costs ~$2,200–$2,500. The
shipped config stays as specified a priori and neither
alternate was adopted — but the sensitivity is a warning that
the +$1,551 is fragile.

## Spec decisions / ambiguities

1. **The full recurrence is implemented, including the
   homodyne period estimator.** The task summary lists the
   chain in condensed form; the period estimator is part of
   Ehlers' published EasyLanguage/TA-Lib recurrence (it feeds
   the detrender scale factor 0.075*Period+0.54) and is
   implemented as published. Unit-tested: the estimator
   recovers a clean 40-bar sine as 40.0 bars mean.
2. **Degrees throughout.** Ehlers' EasyLanguage uses degrees;
   the task spec says phase in degrees. (TA-Lib's C code has a
   known degrees-vs-radians subtlety in this area; this
   implementation follows Ehlers' EasyLanguage, as the spec
   directs.)
3. **Phase uses atan2, not atan.** Ehlers' original used
   ArcTangent(Q2/I2), which is quadrant-blind; the spec says
   atan2(Q,I), which is the correct quadrant-aware form. Phase
   is only updated when I2 != 0 (Ehlers' guard).
4. **Period ramp-up.** Period starts at 0 and the clamp/smooth
   logic takes ~50 bars to settle into [6, 50] (unit-tested:
   period in [6, 50] after bar 120). Warmup 120 covers it.
5. **MAMA lags a 40-bar sine by ~8 bars** (a fifth of a
   cycle) with ~44% amplitude retention, cross-correlation
   0.98 at that lag. The adaptive alpha for a 40-bar cycle is
   ~0.055 — slow by design, since alpha = 0.5 / (360/period).
   "Small lag" in the task brief is relative: the lag is small
   compared with a fixed slow average, not small in absolute
   bars.
6. **Exits are the opposite entries.** Long exit = short-entry
   cross and short exit = long-entry cross, so the system is
   always in the market (modulo the harness stop/trail/max-hold
   exits). The harness exits at bar i+1 open and re-enters on
   the same bar's open.
7. **Entry is edge-based on the cross**, not on the level: the
   first bar MAMA moves from <= FAMA to > FAMA (and the
   mirror). No re-entry while MAMA stays above FAMA.

## What the exits actually did

Shipped run (676 trades): 571 trades ended on the harness stop
and only 105 on the signal exit (opposite cross). The signal
exit is slow relative to the stop — by the time MAMA crosses
back, price has usually already hit the 2xATR stop. Entries are
roughly breakeven on BTC and positive on ETH/HYPE; the exit mix
decides the result.

No bug fixes requiring re-runs, no PnL-selected tuning.
