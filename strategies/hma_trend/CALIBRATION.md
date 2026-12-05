# Hull Moving Average Trend — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| HMA period | 16 | The spec: a medium Hull length; TA-Lib's HMA example period. |
| Derived periods | half = 16//2 = 8, sqrt = int(sqrt(16)) = 4 | Integer truncation exactly as Hull / TA-Lib specify. |
| WMA weights | 1 (oldest) .. n (newest) | Linear weighting per Hull's definition. |
| Entry | close vs HMA + HMA slope, edge-based | The spec: trade the HMA's direction, once per turn. |
| Exit | HMA stops moving in the trade's direction | The spec: the slope flip is the trend-change signal. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | HMA(16) valid from bar 18; 60 leaves ample margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (HMA 16)** | **2570** | **29.7%** | **-18,337.05** | **0.70** | **11,869.31** |
| Alt A faster (HMA 8) | 4610 | 29.5% | -25,094.13 | 0.62 | 15,780.63 |
| Alt B slower (HMA 32) | 1649 | 31.8% | -7,022.67 | 0.88 | 10,728.59 |

Every config loses. The faster HMA churns hardest (4,610 trades,
$15,781 of fees) and loses the most; the slower HMA(32) loses
the least, but still −$7,023 with PF 0.88 — the direction is
"slower is less bad", not "slower is good". The sweep says the
slope-flip exit itself is the problem on 1h crypto, not the
period. Neither alternate was adopted.

## Spec decisions / ambiguities

1. **Integer truncation is literal.** half = 16//2 = 8 and
   sqrt = int(sqrt(16)) = 4, computed from the period, not
   hard-coded — a different period would derive its own halves
   the same way.
2. **WMA weights run 1..n, oldest to newest.** Verified against
   an independent loop implementation in the unit tests
   (hand-computed 204/36 for values 1..8).
3. **HMA is valid from bar 18** (WMA(16) from bar 15, then a
   4-bar WMA of the difference). Signal columns may fire from
   bar 18; the harness enforces the 60-bar warmup at execution
   (unit-tested: no trade executes before bar 60).
4. **Exit is the slope flip, not a cross.** Long exits the
   moment HMA <= HMA[1], even if price is still above the HMA.
   That is per spec — and it is also why the strategy trades
   2,570 times: every HMA wiggle flips the position.
5. **Entries and exits can never coincide**: an entry needs the
   HMA strictly moving in the trade's direction; an exit needs
   it flat or reversed.

## What the exits actually did

Shipped run (2,570 trades): 1,507 signal exits vs 1,063 stop
exits. The signal exit dominates — the slope flip fires
constantly, so positions rarely live long enough to reach the
stop. Win rate 29.7% with PF 0.70 says the average winner does
not cover the average loser even before fees; fees ($11,869)
are a third of the total loss, not the cause of it.

No bug fixes requiring re-runs, no PnL-selected tuning.
