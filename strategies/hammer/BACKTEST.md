# Hammer / Hanging Man (Nison) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: two-sided, next-bar
confirmation; 2xATR stop, 3xATR trail, 120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 36 | 38.9% | +$291.24 | +2.91% | 0.42 | -5.6% | +$8.09 | 1.14 | $406.33 |
| ETH | 39 | 43.6% | +$2,652.86 | +26.53% | 2.13 | -6.0% | +$68.02 | 2.24 | $441.77 |
| HYPE | 41 | 43.9% | +$721.14 | +7.21% | 0.92 | -7.5% | +$17.59 | 1.37 | $223.85 |
| **Combined** | **116** | **42.2%** | **+$3,665.24** | **+12.22%** | **1.95** | **-4.0%** | **+$31.60** | **1.60** | **$1,071.94** |

Exit-reason breakdown: BTC stop 36; ETH stop 37 / signal 2;
HYPE stop 38 / signal 3. Combined: stop 111, signal 5,
max_hold 0. No position was open at the last bar, so Net $
equals the equity move exactly ($30,000 -> $33,665.24).

Side split (combined): longs 94 trades, +$4,397.61;
shorts 22 trades, -$732.37. The hammer (long) side
carries the whole result; the hanging-man (short) side
loses.

## Verdict: net positive on 116 trades -- promising, but read the fine print

Combined +$3,665.24 on 116 trades (win rate 42.2%, PF
1.60, Sharpe 1.95, maxDD -4.0%) is the best candlestick
print in this batch, and it is positive on all three
coins -- but the shape of it is the warning. 111 of 116
exits (96%) are hard stops / trailing stops, only 5 are
opposite-pattern signal exits: the pattern exit is
essentially decorative, and the trades live and die by
the 2xATR stop and the 3xATR chandelier trail. What the
backtest is really measuring is "buy a hammer, ride the
trail" -- and on this window, in this regime, that
worked, mostly on ETH (+$2,653 of the +$3,665, PF 2.24,
Sharpe 2.13). BTC is barely positive (+$291, PF 1.14)
and HYPE is modest (+$721, PF 1.37).

The side split is the second warning: longs make
+$4,398 on 94 trades while shorts lose -$732 on 22.
The hanging-man short is a loser on its own; the
combined figure is a long-side result with a short-side
drag. Gross PnL before the $1,072 of fees is +$4,737.18,
so this is not a fee story -- the edge, if it is one,
survives costs comfortably.

Honest read: a genuine net positive with a clean risk
profile (maxDD -4.0% combined), but concentrated in
ETH, concentrated in longs, and driven by the trailing
stop rather than the pattern exit. 116 trades is a
reasonable sample for a candlestick pattern, yet the
per-coin splits (36/39/41) are thin and the three coins
are not independent bets. Treat it as "worth a second
window" rather than a green light. See CALIBRATION.md
for why the shape parameters drive everything and why
the looser upper-shadow reading (+$633) must not be
chased.

## Mechanism

indicators.py computes EMA(50) and Wilder ATR(14).
signals.py identifies the hammer shape on bar i-1
(lower shadow >= 2x body, upper shadow <= 0.1x range,
body in the upper third), classifies it by the trend
(close below/above EMA(50)), and fires the entry on
bar i only if bar i's close confirms past the shape
bar's high (long) or low (short). Exits are the
confirmed opposite shape with no trend filter. The
house 2xATR stop / 3xATR trail sit behind the pattern
exit, with a 120-bar max hold (never fired).

Source: Steve Nison, Japanese Candlestick Charting
Techniques (1991) --
https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_hammer

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry, plus the confirmation bar
  costs an extra bar of slippage vs the pattern.
- The result is ETH- and long-concentrated; the short
  side loses on its own and BTC is near-flat.
- The pattern exit barely fires (5/116) -- the result
  is a trailing-stop result as much as a pattern result.
- The result is sensitive to the upper-shadow fraction
  (see CALIBRATION.md).
- Never tune the shipped config on this window.
