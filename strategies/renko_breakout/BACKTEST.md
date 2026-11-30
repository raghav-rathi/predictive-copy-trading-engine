# Renko Brick-Range Breakout — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=200 bars.

## Results (shipped config: 1.0xATR bricks, two-box reversal,
20-brick Donchian breakout vs prior bar's levels; 2xATR stop,
3xATR trail, 200-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 73 | 31.5% | +$169.10 | +1.7% | 0.23 | -16.0% | +$2.32 | 1.04 | $730.47 |
| ETH | 72 | 31.9% | -$155.86 | -1.6% | -0.05 | -12.9% | -$2.16 | 0.96 | $460.64 |
| HYPE | 72 | 33.3% | +$206.55 | +2.1% | 0.25 | -10.6% | +$2.87 | 1.05 | $332.10 |
| **Combined** | **217** | **32.3%** | **+$219.79** | **+0.7%** | **0.14** | **-11.4%** | **+$1.01** | **1.02** | **$1,523.21** |

Exit-reason breakdown: BTC stop 73 / signal 0 / max_hold 0;
ETH stop 72 / signal 0 / max_hold 0; HYPE stop 72 / signal 0 /
max_hold 0. Combined: stop 217, signal 0, max_hold 0.
Net % is the final-equity return ($30k combined ->
$30,219.79); Net $ is the sum of closed-trade PnL.

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not
standalone runs): longs 96 trades, 29 wins (30.2%), net
+$708.27 (BTC +$61.02, ETH -$657.55, HYPE +$1,304.80);
shorts 121 trades, 41 wins (33.9%), net -$488.48 (BTC
+$108.08, ETH +$501.69, HYPE -$1,098.25). Neither side has
an edge; the long/short split is noise around zero.

## Verdict: breakeven, and the stop does all the work

Combined +$219.79 on 217 trades (win rate 32.3%, PF 1.02,
Sharpe 0.14) is breakeven -- $1.01 of expectancy per trade
on ~$10k of equity per coin. Two facts about it:

1. **Gross is thin, fees eat most of it.** Gross PnL before
   the $1,523 of fees is +$1,743.00 -- $8.03 per trade
   before costs, $1.01 after. There is no margin here for
   any realistic cost above the modeled 0.055% per side.
2. **The signal exits never fire.** All 217 trades die on
   the 2xATR stop (see CALIBRATION.md): the opposite brick
   extreme is a full range away, so the stop is reached
   first in every case. The trade as run is "breakout
   entry, 2xATR stop, 3xATR trail" -- the Donchian exit
   leg contributes nothing.

The 10-brick variant in CALIBRATION.md is also ~breakeven
(+$815, PF ~1.05), which corroborates the read: the brick
breakout has no edge on this window at either window
length. It is cheap to run and the downside is bounded by
the stop, but do not size on a +$220 print over 217 trades.

## Mechanism

indicators.py walks closes once, maintaining the brick edge
and run direction: continuation bricks at 1 brick beyond
the edge, reversals at 2 bricks (one reversal brick
recorded, edge moves 2 bricks). renko_top20 / renko_bot20
are the max/min of the last 20 completed up-brick tops /
down-brick bottoms, NaN until 5 bricks of that side exist.
signals.py fires long_entry on a close crossing above
renko_top20.shift(1) (short_entry on the mirror below
renko_bot20.shift(1)) and exits on the opposite cross.
The house 2xATR stop / 3xATR trail sit behind the signal
exits, with a 200-bar max hold.

Sources: Renko charts --
https://patternswizard.com/renko-chart/ ; StockSharp Renko
live charts --
https://doc.stocksharp.com/en/api-examples/1895_Renko_Live_Charts_Pimped

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 217 trades is a thin sample for the combined figure, and
  the per-coin splits (72-73 trades each) are thinner.
- The result is entirely stop-driven (100% stop exits):
  it is sensitive to the stop width, which is a house
  parameter, not part of the Renko hypothesis.
- Entries are rare by design (~1 per 85 bars per coin):
  the strategy spends most of the window flat.
- Never tune the shipped config on this window.
