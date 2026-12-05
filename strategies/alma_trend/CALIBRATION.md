# Arnaud Legoux Moving Average Trend — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| ALMA window | 9 | The spec: TA-Lib's ALMA example window. |
| Offset / sigma | 0.85 / 6.0 | The spec: m = floor(0.85·8) = 6, s = 9/6 = 1.5. |
| Weights | Gaussian, index 0 = oldest bar | Per Legoux & Kouzis-Loukas / TA-Lib; peak weight at i = m = 6. |
| Entry | close vs ALMA + ALMA slope, edge-based | The spec: trade the ALMA's direction, once per turn. |
| Exit | ALMA stops moving in the trade's direction | The spec: the slope flip is the trend-change signal. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | ALMA(9) valid from bar 8; 60 leaves ample margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (ALMA 9, 0.85, 6)** | **3066** | **29.2%** | **-19,686.72** | **0.69** | **13,405.54** |
| Alt A faster (ALMA 6, 0.8, 6) | 4484 | 27.9% | -24,662.27 | 0.61 | 15,061.45 |
| Alt B slower (ALMA 12, 0.85, 6) | 2871 | 28.6% | -18,913.83 | 0.70 | 13,004.00 |

Every config loses. The faster ALMA churns hardest (4,484 trades)
and loses the most; the slower ALMA(12) is barely less bad
(−$18,914 vs −$19,687). Unlike HMA, slowing ALMA down does not
help much — the Gaussian window already centres near the newest
bars, so the slope still flips constantly at any window. Neither
alternate was adopted.

## Spec decisions / ambiguities

1. **m is a floor, not a round.** floor(0.85·8) = 6; the peak
   weight is w[6] = 1.0, verified in the unit tests along with
   hand-computed weights (w[0] = exp(−36/4.5), w[8] =
   exp(−4/4.5)).
2. **Index 0 is the oldest bar.** The convolution is built so
   w[0] multiplies the oldest close in the window; verified
   against an independent loop implementation.
3. **ALMA is valid from bar 8.** Signal columns may fire from
   bar 8; the harness enforces the 60-bar warmup at execution
   (unit-tested: no trade executes before bar 60).
4. **Exit is the slope flip, not a cross.** Long exits the
   moment ALMA <= ALMA[1], even if price is still above the
   ALMA. Same churn mechanism as hma_trend — and the worst
   trade count in the batch (3,066).
5. **Entries and exits can never coincide**: an entry needs the
   ALMA strictly moving in the trade's direction; an exit needs
   it flat or reversed.

## What the exits actually did

Shipped run (3,066 trades): 2,024 signal exits vs 1,042 stop
exits. Two-thirds of all trades die on the slope flip. Win rate
29.2% with PF 0.69 says the average winner does not cover the
average loser even before fees; fees ($13,406) are two-thirds
of the total loss — the strategy is mostly paying to churn.

No bug fixes requiring re-runs, no PnL-selected tuning.
