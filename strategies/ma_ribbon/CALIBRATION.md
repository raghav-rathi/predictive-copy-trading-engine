# Moving Average Ribbon — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Ribbon spans | (10, 15, 20, 25, 30, 35, 40, 45) | The canonical ribbon: eight EMAs spaced 5 apart, fastest 10 to slowest 45 (Investopedia). |
| Entry | full ribbon order + price on the right side of the fastest EMA, first bar of the regime | The spec: the whole ribbon must agree, and the entry fires once per regime. |
| Exit | fastest crosses the second-fastest | The spec: the two fastest lines tangle first when a trend turns; waiting for a full inversion would give the move back. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 55 | EMA(45) needs 45 bars; 55 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped spans (10..45)** | **600** | **32.7%** | **+196.69** | **1.01** | **4622.05** |
| Alt spans (5..40) | 852 | 30.2% | -4217.59 | 0.87 | 5909.18 |
| Alt spans (20..55) | 381 | 34.6% | +173.10 | 1.01 | 3028.69 |

The faster ribbon is clearly worse (-$4,218, PF 0.87): a
5-bar fastest EMA tangles constantly, so the regime filter
fires far more often (852 trades) and mostly on noise. The
slower ribbon is a dead heat with shipped (+$173 vs +$197,
same PF 1.01) on 219 fewer trades — it trades less and pays
$1,593 less in fees for the same nothing. Neither was
adopted: the slower alternate matching shipped to the dollar
is what two no-edge configurations look like, not evidence
that either span set has an edge.

## Spec decisions / ambiguities

1. **Full order, strict.** Ascending means rib_1 > rib_2 >
   ... > rib_8 with every inequality strict; equal EMAs (e.g.
   a flat series) never count as ordered.
2. **Entry is edge-based on the regime, not on price.** The
   entry fires on the first bar the ribbon is fully ordered
   with price on the right side of rib_1 — not on a price
   cross of rib_1. If the ribbon orders while price is on the
   wrong side, no entry fires until the next regime.
3. **Exit watches only rib_1 vs rib_2.** A long exits when the
   fastest EMA crosses below the second-fastest, even if the
   other six EMAs are still perfectly ordered.
4. **EMAs use adjust=False, min_periods=n** (as in
   strategies/base.py ema). EMA(45) is NaN until 45 bars; no
   entry can fire before the slowest line exists.
5. **The first regime can be masked.** If the ribbon is already
   ordered when EMA(45) first becomes valid, no entry fires —
   the ordering "happened" during the NaN warmup. Warmup 55
   bars means the harness ignores this region anyway.

## What the exits actually did

Shipped run (600 trades): 480 trades ended on the harness stop
/ trail and only 120 on the signal exit (the fast-EMA cross).
The ribbon-order exit is a slow exit — by the time the two
fastest EMAs cross back, price has usually already hit the
2xATR stop. The stop-heavy mix is the story of this strategy:
entries are roughly breakeven, and the exit timing decides
the small scratch.

No bug fixes requiring re-runs, no PnL-selected tuning.
