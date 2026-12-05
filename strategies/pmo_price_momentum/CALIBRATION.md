# Price Momentum Oscillator — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| First smoothing | customEMA(roc, 35) | The spec (Swenlin's canonical PMO): 35-period first smoothing. |
| Second smoothing | customEMA(10 × smooth1, 20) | The spec: 20-period second smoothing, ×10 scaling. |
| Signal line | standard EMA(PMO, 10) | The spec: the canonical 10-period PMO signal. |
| Custom EMA alpha | 2 / period | The spec: Swenlin's smoothing constant, NOT 2/(period+1). Unit-tested to distinguish the two (37/35 vs 38/36 at the second step). |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 150 | Custom-EMA(35,20) + signal EMA(10) + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|
| **Shipped (35/20)** | **1074** | **-1,462.02** | **0.97** | **8,458.52** |
| Alt A faster (20/10) | 1644 | -8,110.06 | 0.86 | 9,947.55 |
| Alt B slower (50/30) | 860 | -958.48 | 0.98 | 6,891.77 |

Faster smoothing is a disaster (−$8,110 on 1,644 trades):
the cross fires constantly and fees eat everything. Slower
smoothing is marginally less negative (−$958, PF 0.98) on
214 fewer trades and $1,567 less in fees, but it stays
negative — slowing the cross helps the churn without
creating an edge. Neither alternate was adopted.

## Spec decisions / ambiguities

1. **Custom EMA alpha is 2/period, seeded from the first
   input value.** This is the Swenlin definition and the
   single most common PMO implementation error is using the
   span convention 2/(period+1). The test suite pins it
   with hand-computed values (37/35 and 1431/1225) that
   differ under the span convention.
2. **The signal line is a standard EMA**, not a custom one:
   the spec says "signal = standard EMA(PMO, 10)", so it
   uses `strategies.base.ema` (alpha = 2/11, adjust=False,
   min_periods=10). It is valid from bar 10.
3. **The ×10 scaling** is applied to smooth1 before the
   second custom EMA (per the spec: customEMA(10*smooth1,
   20)), not after. Scaling before vs after the EMA is
   equivalent for a linear filter with a seeded start only
   up to the seed transient; the spec's order is followed
   literally.
4. **NaN handling in the custom EMA:** NaN inputs are
   skipped and the previous value carries; leading NaNs
   (roc is NaN on bar 0) stay NaN. PMO is therefore valid
   from bar 1.

## What the exits actually did

Shipped run (1,074 trades): 772 stop exits vs 302 signal
exits. The cross exit catches about a quarter of trades;
the rest hit the 2xATR stop first. Gross PnL before fees is
+$6,996.50 — the signal is roughly breakeven and the
$8,458.52 fee load is what turns it into a loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
