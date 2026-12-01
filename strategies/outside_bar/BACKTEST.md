# Outside Bar (mother-bar breakout) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: long on a close above the mother
high (above EMA(50)), short on a close below the mother low
(below EMA(50)); exit on a close back through the opposite
side of the mother bar; 2xATR stop, 3xATR trail, 120-bar
max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 227 | 39.2% | -$471.52 | -4.72% | -0.11 | -23.1% | -$2.08 | 0.96 | $2,376.98 |
| ETH | 243 | 32.9% | -$1,472.68 | -14.73% | -0.66 | -35.3% | -$6.06 | 0.89 | $1,977.27 |
| HYPE | 256 | 30.9% | -$1,960.79 | -19.61% | -0.95 | -24.1% | -$7.66 | 0.84 | $1,123.83 |
| **Combined** | **726** | **34.2%** | **-$3,904.98** | **-13.02%** | **-0.84** | **-23.9%** | **-$5.38** | **0.89** | **$5,478.07** |

Exit-reason breakdown: BTC stop 178 / signal 49; ETH stop
198 / signal 44 / max_hold 1; HYPE stop 192 / signal 64.
Combined: stop 568, signal 157, max_hold 1. Net $ / Net %
are closed-trade figures. End equity is $26,272.13
($30k -> $26,272.13, -$3,727.87); the +$177.12 gap vs the
closed-trade net is unrealized mark-to-market on positions
still open at the final bar (BTC +$32.54, ETH +$34.24,
HYPE +$110.34).

## Verdict: a clear loser -- churn that bleeds on stops

Combined -$3,904.98 on 726 trades (win rate 34.2%, PF
0.89, Sharpe -0.84) is the worst batch-52 result by a
wide margin, and the shape of it is the diagnosis: 568
of 726 trades (78%) exit on the 2xATR stop. The mother-bar
breakout is being bought and sold into noise -- price
crosses the mother high/low constantly, and the 2xATR
stop is close enough that most breakouts reverse into it
before the failed-breakout exit or any trend move can
develop. Gross PnL before the $5,478 of fees is
+$1,573.09, so this IS partly a fee story: at 726 trades
the 0.055%-per-side round-trip cost eats $7.54 per trade
on average, against a -$5.38 expectancy. But even gross
of fees the edge is thin (+$1,573 over 726 trades is
+$2.17 per trade before costs, PF would still be ~1.0),
so removing fees would not rescue it -- the setup has no
real edge here, and the churn turns a breakeven idea into
a -13% one.

Honest read: the outside-bar breakout as specified is a
high-frequency stop-loss machine on 1h crypto. The EMA(50)
filter does not save it (see CALIBRATION.md: EMA 20 and
EMA 100 are both worse). Do not trade this; the only
direction that helps is a much stricter mother-bar size
filter, and even that only reaches breakeven (see
CALIBRATION.md -- do not chase it).

## Mechanism

indicators.py computes Wilder ATR(14), EMA(50), and the
median range of the prior 20 bars. signals.py flags
outside bars (engulfing prior bar, range >= 1.3x median),
freezes the mother high/low, and fires long_entry on a
close above the mother high (close above EMA(50)) and
short_entry on a close below the mother low (close below
EMA(50)). long_exit / short_exit fire on a close back
through the opposite side of the mother bar. The house
2xATR stop / 3xATR trail sit behind the signal exits,
with a 120-bar max hold (fired once, on ETH).

Source: Al Brooks, Reading Price Charts Bar by Bar; Larry
Williams outside-bar concept; Investopedia --
https://www.investopedia.com/terms/o/outsidebar.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 726 trades is a large sample for the combined figure,
  but the three coins are not independent bets, and the
  per-coin max drawdowns (-23% to -35%) are the more
  honest risk picture than the -13% combined net.
- The result is dominated by the 2xATR stop (78% of
  exits); the failed-breakout signal exit is secondary.
- Never tune the shipped config on this window.
