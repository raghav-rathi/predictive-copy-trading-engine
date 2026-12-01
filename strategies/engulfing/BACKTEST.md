# Engulfing (Bulkowski bullish/bearish) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: two-sided engulfing, volume
filter 1.2x on, opposite-pattern exit; 2xATR stop,
3xATR trail, 120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 120 | 30.0% | -$2,639.02 | -26.39% | -2.25 | -26.5% | -$21.99 | 0.58 | $1,143.08 |
| ETH | 104 | 39.4% | -$544.34 | -5.44% | -0.21 | -15.4% | -$5.23 | 0.90 | $847.85 |
| HYPE | 109 | 33.0% | -$618.98 | -6.19% | -0.50 | -14.9% | -$5.68 | 0.89 | $540.64 |
| **Combined** | **333** | **33.9%** | **-$3,802.34** | **-12.67%** | **-1.53** | **-14.1%** | **-$11.42** | **0.78** | **$2,531.57** |

Exit-reason breakdown: BTC stop 91 / signal 29; ETH stop 68 /
signal 36; HYPE stop 78 / signal 31. Combined: stop 237,
signal 96, max_hold 0. Net % is the final-equity return on
the $30k combined start; closed-trade net (-$3,802.34)
differs from the equity move ($30,000 -> $26,547.86,
-$3,452.14) by +$350.20 of open-position mark-to-market at
the last bar -- a position was still open at window end.

## Verdict: a loser on 333 trades -- no edge, do not trade it

Combined -$3,802.34 on 333 trades (win rate 33.9%, PF 0.78,
Sharpe -1.53) is a clear loser, and the shape of it is the
condemnation: 237 of 333 exits (71%) are hard stops, only
96 are opposite-pattern signal exits. The pattern fires
often (333 entries in ~8.5 months across three coins) and
most of those entries run straight into the 2xATR stop.
BTC is the worst of it (-$2,639, PF 0.58, maxDD -26.5%,
Sharpe -2.25) -- the BTC leg alone is a quarter of the
starting equity gone. Gross PnL before the $2,532 of fees
is -$1,270.77, so this is not a fee story either: the
pattern loses before costs, and the 333-trade churn makes
the fees worse.

The volume filter is doing real work (see
CALIBRATION.md: filter off is -$12,291 on 1,060 trades),
but "least bad" is not an edge -- every variant loses,
and the shipped config is still -$3,802. The engulfing
pattern on 1h crypto is a mean-reversion bet into a
trend that keeps running: the engulfing bar is usually
a counter-trend spike, not a reversal, and the 2xATR
stop is where the trade dies.

Honest read: the pattern as specified fires too often,
reverses too rarely, and loses on all three coins. It is
a reject. See CALIBRATION.md for why the volume filter
helps but cannot save it, and why the 1.5x reading
(-$3,910) must not be chased either.

## Mechanism

indicators.py computes EMA(50), Wilder ATR(14), and the
20-bar volume average through the prior bar. signals.py
fires long_entry when a red candle is fully engulfed by
the next green candle (larger body, open <= red close,
close >= red open) with the close below EMA(50) and
engulfing-bar volume > 1.2x the average; short_entry is
the mirror. Exits are the opposite engulfing shape
plus the volume filter, with no trend filter (an entry
is taken in-trend, so the opposite pattern would
otherwise almost never fire before the stop). The house
2xATR stop / 3xATR trail sit behind the pattern exit,
with a 120-bar max hold (never fired).

Source: Thomas Bulkowski, Encyclopedia of Candlestick
Charts; StockCharts --
https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_engulfing_pattern

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 333 trades is a large sample for a candlestick pattern
  -- the loss is not a small-sample fluke, it is the
  pattern's behaviour on this data.
- The result is sensitive to the volume filter (see
  CALIBRATION.md), which is an adaptation of the
  textbook pattern (Bulkowski's volume condition is a
  "nice to have", not a hard rule).
- Never tune the shipped config on this window.
