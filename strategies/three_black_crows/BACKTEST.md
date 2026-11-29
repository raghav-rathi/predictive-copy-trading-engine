# Three Black Crows — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=10 bars.

## Results (shipped config: strict Three Black Crows, SHORT
only; exit on first bullish close; 2xATR stop, 3xATR trail,
24-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 2 | 0.0% | -$68.74 | -0.7% | -1.37 | -0.7% | -$34.37 | 0.00 | $28.68 |
| ETH | 3 | 33.3% | -$104.32 | -1.0% | -1.31 | -1.2% | -$34.77 | 0.09 | $21.77 |
| HYPE | 4 | 25.0% | -$12.71 | -0.1% | -0.21 | -0.5% | -$3.18 | 0.77 | $20.29 |
| **Combined** | **9** | **22.2%** | **-$185.77** | **-0.6%** | **-1.59** | **-0.7%** | **-$20.64** | **0.22** | **$70.73** |

Exit-reason breakdown: BTC signal 2; ETH signal 2, stop 1;
HYPE signal 4. Combined: signal 8, stop 1, max_hold 0.
Net % is the final-equity return ($30k combined ->
$29,814.23); Net $ is the sum of closed-trade PnL. Gross
PnL before the $70.73 of fees is -$115.04, so this is not
a fee story — the trades themselves lose.

Pattern counts in-window (see CALIBRATION.md): strict
Three Black Crows fires 2x on BTC, 3x on ETH, 4x on HYPE —
9 signals, 9 trades, one trade per pattern, no overlaps.

## Verdict: loser — the pattern barely exists on 1h crypto, and the 9 times it fired it lost

Combined -$185.77 on 9 trades (win rate 22.2%, PF 0.22,
Sharpe -1.59) is a clean loss, but the honest headline is
the sample size: the strict pattern fired only 9 times in
~8.5 months across three coins. Nothing about 9 trades can
settle whether the pattern has an edge; what it does
settle is that the textbook pattern, as specified, is
nearly untradeable on hourly crypto — it is a
once-a-month-per-coin event, not a strategy.

1. **Rarity is the result.** Long-bodied down candles are
   common (~11–13% of bars: 750 BTC, 687 ETH, 806 HYPE),
   but requiring three in a row with strictly descending
   closes AND each opening inside the prior body collapses
   that to 2–4 events per coin. The opens-within-body rule
   is the binding constraint (dropping it roughly doubles
   to triples the count — see CALIBRATION.md).
2. **The exits did their job; the entries did not.** 8 of
   9 trades exited on the signal (first bullish close),
   only 1 hit the stop. The shorts were simply entered
   into candles that kept falling for a bar or two and
   then bounced — the classic problem of shorting the
   third leg of a completed move on a 1h chart.
3. **The relaxed variant loses more.** Dropping the
   opens-within-body rule gives 21 trades and -$527.57
   (PF 0.27). Loosening the pattern does not find edge;
   it finds more losing trades.
4. **No coin is green.** BTC 0/2, ETH 1/3, HYPE 1/4 —
   uniformly negative, so this is not one bad coin
   dragging a good pattern down.

Honest read: do not ship this as a live signal. The
pattern is too rare to matter and negative on the only
sample it produced. If the idea is ever revisited, it
needs a different timeframe (daily bars, where the
pattern was defined) or a looser definition — but that
would be a different strategy, not a calibration of
this one.

## Mechanism

indicators.py flags per-bar long-bodied down candles
(body >= 60% of range, close in the bottom 25% of the
range, range > 0) and the strict three-bar pattern
(three long-bodied down candles, closes strictly
descending, bars 2 and 3 each opening within the prior
candle's body). signals.py fires short_entry on the
3rd crow's close (harness enters at the next bar's
open) and short_exit on any bullish close (C > O) —
the harness only consults it while a short is open, so
it is exactly the first bullish close after entry.
No longs ever. The house 2xATR stop / 3xATR trail sit
behind the signal exit, with a 24-bar max hold.

Source: Three Black Crows — classic candlestick pattern
(Nison) — https://www.investopedia.com/terms/t/three-black-crows.asp

## Limitations

- 9 trades total: every aggregate statistic (Sharpe,
  PF, win rate) is noise-level; the per-coin figures
  are 2–4 trades each.
- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- The pattern was defined on daily bars; applying it to
  1h bars is a timeframe transplant, and the rarity
  found here is consistent with that mismatch.
- Never tune the shipped pattern on this window.
