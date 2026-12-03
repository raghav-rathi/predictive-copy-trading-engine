# Price Channel Breakout — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Channel length | 20 bars | The canonical Donchian / price-channel length (StockCharts). |
| Channel basis | prior 20 bars (shifted 1) | The current bar's high/low must not define its own breakout level. |
| Entry | close crosses the channel high / low | The spec: a breakout is a close outside the range. |
| Exit | close crosses the channel midpoint | Documented choice: bank the breakout halfway back instead of waiting for a full round trip to the opposite edge. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | Channel valid from bar 20; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped 20-bar channel** | **727** | **34.3%** | **-1679.41** | **0.95** | **5444.17** |
| Alt 10-bar channel | 1186 | 31.5% | -8495.91 | 0.80 | 7754.59 |
| Alt 40-bar channel | 484 | 32.0% | -3006.79 | 0.86 | 3403.54 |

Both alternates are worse than shipped: the 10-bar channel
trades far more often (1,186 trades) and loses -$8,496 — a
shorter channel is pure whipsaw on 1h crypto; the 40-bar
channel trades less (484) but still loses more (-$3,007, PF
0.86), so the rarer breakouts it catches are not better ones.
The shipped 20-bar length is the best of the three by
$1,300–$6,800, but all three lose — the channel length is not
the problem, the breakout premise on this window is. Neither
was adopted.

## Spec decisions / ambiguities

1. **Midpoint exit, not opposite edge.** The task offered the
   midpoint or the opposite channel edge; the midpoint was
   chosen and documented in signals.py: it banks a breakout
   early and cuts a failed breakout before it gives everything
   back. In practice the stop fires first most of the time
   (574 of 727 exits), so the choice rarely binds.
2. **Channel is the prior 20 bars.** Donchian(20) is shifted
   one bar: channel_high[i] is the max high over bars i-20..
   i-1. Without the shift a close could never exceed a high
   that includes its own bar.
3. **Cross is strict.** A breakout requires the close strictly
   above the channel high on bar i and at or below it on bar
   i-1 (and the mirror below). A close exactly on the level
   never breaks out.
4. **The first breakout can be masked.** If price is already
   outside the channel when it first becomes valid, no cross
   fires — the break "happened" during the NaN warmup. Warmup
   30 bars means the harness ignores this region anyway.
5. **No re-entry while price stays outside.** Entries are
   edge-based: one entry per crossing bar.

## What the exits actually did

Shipped run (727 trades): 574 trades ended on the harness stop
/ trail and only 153 on the signal exit (the midpoint cross).
The midpoint exit is a slow exit relative to the stop: by the
time price retraces halfway back into the range, the 2xATR
stop has usually already fired. The stop-heavy mix is the
story of this strategy — breakouts fail fast on 1h crypto,
and the exit that was meant to bank them rarely gets the
chance.

No bug fixes requiring re-runs, no PnL-selected tuning.
