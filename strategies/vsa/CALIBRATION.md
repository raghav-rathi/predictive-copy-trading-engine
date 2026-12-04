# Volume Spread Analysis — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Lookback (averages, new high) | 20 bars | The source guides describe "average" spread/volume and a "new high" without a number; 20 bars is the standard short lookback. |
| Narrow spread | spread < 0.5 x SMA(spread, 20) | "Narrow" = half the average spread or less. |
| Wide spread | spread > 1.5 x SMA(spread, 20) | "Wide" = half again the average spread or more. |
| Stopping-volume threshold | v > 1.8 x SMA(v, 20) | "~2x average volume", with a small margin so ordinary busy bars do not qualify. |
| Upthrust volume | v > SMA(v, 20) | "High volume" = above average. |
| Upthrust new high | h > max(h of prior 20 bars) | A push to a new high over the same 20-bar lookback. |
| Entry | setup bar + next-bar confirmation (close in the setup's direction) | The spec: a setup alone never enters; confirmation cuts churn from single-bar prints that reverse. An unconfirmed setup is dropped, not carried. |
| Exit | opposite confirmed setup | The spec: the mirror setup with its own confirmation closes the trade. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | 20-bar averages need 20 bars; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (0.5 / 1.5 / 1.8x)** | **815** | **36.2%** | **-3543.26** | **0.89** | **6080.51** |
| Alt stricter (0.35 / 2.0 / 2.5x) | 419 | 35.3% | -1140.47 | 0.94 | 3291.91 |
| Alt looser (0.7 / 1.25 / 1.5x) | 1554 | 33.5% | -10898.79 | 0.76 | 9254.88 |

The looser alternate is clearly worse (-$10,899, PF 0.76):
nearly twice the trades, mostly noise prints, and $3,174
more in fees. The stricter alternate is less bad (-$1,140,
PF 0.94 on 419 trades) — rarer, higher-quality setups lose
less — but it is still a loser with PF below 1, so it was
NOT adopted: picking the least-bad threshold set after
seeing the numbers would be tuning to this window, and a
stricter filter on a no-edge signal is still a no-edge
signal. The direction of the sweep (stricter = less bad) is
consistent with the setups being mostly noise: fewer prints,
less damage.

## Spec decisions / ambiguities

1. **"Narrow" / "wide" / "~2x" are readings, not quotes.**
   The guides say narrow spread, wide spread, and volume
   about twice the average without numbers. 0.5x / 1.5x /
   1.8x are the a priori readings chosen here; the sweep
   shows the outcome moves with them but no setting wins.
2. **Volume lower than each of the prior 2 bars** is taken
   literally: v < v[-1] AND v < v[-2], not v below the
   2-bar average.
3. **Close mid-to-high** for stopping volume is c above the
   bar's midpoint (h+l)/2; **close below midpoint** for
   upthrust is c below it. The midpoint is the natural
   reading of "mid".
4. **Confirmation is the immediately following bar only.**
   A setup whose next bar does not close in its direction
   is dropped; the strategy does not wait two bars.
5. **Bull/bear setups are mutually exclusive by
   construction** (no-demand is an up bar; no-supply and
   stopping volume are down bars with opposite
   close-in-range requirements; an upthrust closes below
   its midpoint while stopping volume closes above it), so
   long_entry and short_entry can never fire together.
6. **Averages include the current bar** (rolling SMA over
   the window ending on bar i), matching the other
   strategies' conventions.

## What the exits actually did

Shipped run (815 trades): 536 trades ended on the harness
stop / trail and 279 on the signal exit (the opposite
confirmed setup). The signal exit is slow by design — it
needs a full opposite setup plus a confirmation bar — so by
the time it fires, price has usually already hit the 2xATR
stop. The stop-heavy mix is the story of this strategy:
confirmed setups reverse often enough that the stop, not the
signal, does most of the closing.

No bug fixes requiring re-runs, no PnL-selected tuning.
