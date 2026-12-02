# Z-Score Mean Reversion — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Z-score window | 20 | The standard z-score lookback; SMA(20) + sample std(20). |
| Entry | z < -2.0 (long) / z > +2.0 (short), level-based | The spec: +/-2 sigma is the conventional statistical stretch. |
| Exit | z >= 0 (long) / z <= 0 (short), level-based | The spec: reversion to the mean, z = 0. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 40 | Z-score needs 20 bars; 40 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (entry 2.0, exit 0)** | **1155** | **42.3%** | **-16988.80** | **0.59** | **6062.45** |
| Alt (entry 2.5, exit 0) | 592 | 40.7% | -10261.90 | 0.61 | 3852.36 |
| Alt (entry 2.0, exit 0.5) | 1161 | 47.1% | -16670.19 | 0.57 | 6260.11 |

A wider +/-2.5 entry loses less in dollars (-$10,262 on half
the trades) with a slightly better profit factor, but it is still
a large loser with a 40.7% win rate — waiting for a deeper
stretch does not fix the falling-knife problem, it just trades
less often. Exiting early at +/-0.5 lifts the win rate to 47.1%
but changes almost nothing in dollars (-$16,670) and worsens
the profit factor. Neither alternate was adopted: picking either
on this window would be PnL-tuning a still-losing configuration.

## Spec decisions / ambiguities

1. **Level-based, not edge-based.** Every bar with z beyond
   +/-2 is an entry signal and every bar at/past 0 is an exit
   signal (the harness takes the first, since it holds one
   position at a time). A stretch that persists for several bars
   does not queue multiple entries.
2. **Zero std is NaN, not 0.** Unlike strategies/zscore_reversion
   (which fills 0.0), a zero rolling std makes z NaN here, so
   flat prices fire no signal at all — including no exit.
3. **Sample std (ddof=1).** The z-score uses the pandas rolling
   sample standard deviation, matching the Bollinger construction.
4. **Difference vs the other z-score strategies.** zscore_reversion
   enters/exits on the CROSS through +/-2 / 0 and fills zero-std
   z with 0.0; mean_reversion_zscore enters only on the cross
   BACK through +/-2 with an SMA(50) slope filter. This strategy
   is the plain level-based version with no filter.
5. **Entry threshold is strict.** Exactly z = +/-2.0 does not
   enter; the exit at exactly z = 0 does fire (>= / <=).

## What the exits actually did

Shipped run (1,155 trades): 662 trades ended on the harness stop
/ trail and 493 on the signal exit (z back to 0). The stop-heavy
exit mix is the story of this strategy: stretches keep extending
instead of reverting, so the risk layer does most of the exiting.

No bug fixes requiring re-runs, no PnL-selected tuning.
