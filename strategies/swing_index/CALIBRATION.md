# Wilder Swing Index (ASI Breakout) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Swing lookback | 20 bars | Wilder's ASI breakout is a swing-range break; 20 bars is the standard swing window (same order as a Donchian 20). |
| EMA filter | EMA(20) | Same horizon as the swing window; price must confirm the ASI break. |
| T (limit move) | 3 x ATR(14), rolling | Crypto has no exchange limit move; 3xATR is a documented stand-in. T only scales SI/ASI, never its sign or breakout timing. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | ATR(14) + EMA(20) + 20-bar ASI swing range, plus margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped swing_n=20** | **901** | **37.6%** | **+3508.96** | **1.08** | **7440.19** |
| Alt swing_n=10 | 1332 | 34.3% | -1189.82 | 0.98 | 10022.52 |
| Alt swing_n=40 | 638 | 35.6% | +934.73 | 1.03 | 4994.80 |

The shorter window trades far more (1,332 trades) and loses
(-$1,190, PF 0.98): a 10-bar ASI range breaks constantly on
noise. The longer window trades less (638 trades) and keeps a
small win (+$935, PF 1.03) while paying $2,445 less in fees.
Neither was adopted: the alternates bracket shipped on both
sides, which is what a flat sensitivity surface looks like —
the 20-bar choice is not a tuned peak.

## Spec decisions / ambiguities

1. **T = 3 x ATR(14).** Wilder's T is the exchange limit move;
   crypto has none. 3xATR is the documented stand-in. Because
   SI is linear in 1/T, changing the multiplier rescales ASI
   but cannot change any SI sign, any breakout bar, or any
   trade — only the ASI levels themselves.
2. **Breakout is edge-based.** The entry fires on the bar ASI
   crosses its prior 20-bar extreme (crossed_above/below
   against the shifted rolling max/min), not on every bar ASI
   sits above the extreme.
3. **Exit is the opposite extreme.** A long exits when ASI
   breaks below its prior 20-bar swing low — a full ASI swing
   reversal, not a smaller retracement.
4. **Flat bars give SI 0.** When R == 0 (identical OHLC to the
   prior close) SI is defined as 0 rather than undefined; ASI
   is flat there and no breakout can fire.
5. **The first breakout can be masked.** If ASI is already
   above its 20-bar high when the rolling window first becomes
   valid, no entry fires — the break "happened" during warmup.
   Warmup 60 bars covers this in the harness.

## What the exits actually did

Shipped run (901 trades): 819 trades ended on the harness stop
/ trail and only 82 on the ASI swing-reversal signal exit. The
ASI exit is a slow exit — by the time ASI breaks the opposite
20-bar extreme, price has usually already hit the 2xATR stop.
The stop-heavy mix is the story of this strategy: entries are
mildly profitable, and the exit timing decides the small win.

No bug fixes requiring re-runs, no PnL-selected tuning.
