# Hurst Exponent Regime Filter — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Hurst window | 100 log returns (101 closes) | Long enough for a stable R/S estimate on 1h bars, short enough to adapt within the window. |
| Hurst thresholds | trend > 0.55, mean-reversion < 0.45 | Symmetric 0.05 bands around the 0.5 random-walk value; the dead zone keeps the system flat when the regime is unreadable. |
| Trigger EMAs | EMA(12) / EMA(26) | The canonical MACD fast/slow pair as a cross trigger. |
| Entry | trade the cross in trend regime, fade it in mean-reversion regime | The spec: persistence means follow the cross, anti-persistence means fade it. |
| Exit | the cross opposite to the entry cross, same regime | The spec: exit on the opposite EMA cross. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 120 | Hurst needs 101 closes; 120 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (window 100, 0.55/0.45)** | **570** | **31.8%** | **-3194.99** | **0.87** | **4449.72** |
| Alt window=50 | 570 | 34.0% | -441.82 | 0.98 | 4508.94 |
| Alt thresholds 0.60/0.40 | 371 | 31.5% | -38.45 | 1.00 | 2909.56 |

Both alternates are near-scratch (PF 0.98–1.00) rather than
wins: a shorter Hurst window reacts faster but noisier, and
wider thresholds trade less and pay less in fees. Neither was
adopted: a PF of 1.00 on a few hundred trades is a coin flip,
and picking a threshold pair on this window would be
PnL-tuning a losing configuration.

## Spec decisions / ambiguities

1. **R/S on log returns, not prices.** The Hurst exponent is
   estimated from 100 log returns (101 closes): demean,
   cumulative sum, R = range, S = sample std, H =
   log(R/S)/log(50).
2. **Dead zone blocks entries, and exits too.** Exits are
   defined regime-wise (the cross opposite to the entry
   cross), so if H drifts into the dead zone mid-trade no
   signal exit fires; the harness stop / trail / max-hold
   closes the trade. This is the literal reading of "exit on
   the opposite EMA cross" in a regime system.
3. **Long exit is the same boolean as short entry** (and
   short exit the same as long entry): the exit is the mirror
   trade's entry signal.
4. **R/S small-sample bias is disclosed, not corrected.**
   At n=100 a random walk reads ~0.62 median, so the trend
   regime is over-populated. No bias correction was applied
   because the spec fixes the thresholds a priori.
5. **Constant prices give NaN Hurst** (zero return variance):
   no regime, no entries — verified in tests.

## What the exits actually did

Shipped run (570 trades): 491 trades ended on the harness
stop / trail and only 79 on the signal exit (the opposite
cross). The EMA cross is a slow exit — by the time the fast
EMA crosses back, price has usually already hit the 2xATR
stop. The stop-heavy mix is the story of this strategy:
entries are roughly breakeven before fees, and the exit
timing decides the loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
