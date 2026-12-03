# On-Balance Volume Trend System — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| OBV | sign(close change) * volume, cumulated | Granville's definition; 0 on an unchanged close. |
| Price line | SMA(20) | The canonical short trend line for the price side of the filter. |
| Entry | OBV direction flips AND close on the trend side of SMA(20) | The spec: volume confirms the price trend. |
| Exit | OBV direction flips against the trade | The spec: the flip is the whole exit thesis. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 25 | SMA(20) needs 20 bars; 25 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (SMA20)** | **4986** | **25.6%** | **-24606.85** | **0.55** | **17768.56** |
| Alt (SMA50) | 4904 | 25.7% | -24769.71 | 0.54 | 17473.10 |
| Alt (SMA10) | 5188 | 25.7% | -24644.34 | 0.55 | 18312.36 |

All three configs lose ~$24.6k with ~5,000 trades. The SMA length
is irrelevant: the OBV flip fires on nearly every bar regardless
of the price filter, so the trade count, win rate, and loss are
essentially unchanged. The failure is the raw flip trigger itself,
not the filter length. Neither alternate was adopted.

## Spec decisions / ambiguities

1. **Flip means direction change, not level.** An entry needs
   obv_dir to change to +1/-1 from something else (including 0);
   staying +1 for ten bars is one entry, not ten.
2. **Exits are level-based.** Once in a trade, any bar with
   obv_dir against the position exits — the flip that entered the
   opposite side is also the exit for the current side.
3. **Unchanged closes are neutral.** obv_dir == 0 is neither an
   entry nor an exit; the position rides through flat bars.
4. **SMA filter on entries only.** Exits ignore the price line —
   an OBV flip against the trade exits even while price is still
   on the trend side of SMA(20).

## What the exits actually did

Shipped run (4,986 trades): 4,535 trades ended on the signal exit
(the OBV flip) and only 451 on the harness stop / trail. The flip
is the whole system — entries and exits are both flip-driven, so
the book turns over every few bars and the fee + slippage drag
($17,769) dominates the result. The stop rarely gets a chance to
fire because the flip exits first.

No bug fixes requiring re-runs, no PnL-selected tuning.
