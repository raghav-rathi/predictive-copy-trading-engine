# Upside-Gap Two Crows (Nison bearish reversal) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: short on pattern completion, exit
on a close above SMA(20); 2xATR stop, 3xATR trail, 120-bar
max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 0 | -- | $0.00 | 0.00% | 0.00 | 0.0% | $0.00 | -- | $0.00 |
| ETH | 0 | -- | $0.00 | 0.00% | 0.00 | 0.0% | $0.00 | -- | $0.00 |
| HYPE | 0 | -- | $0.00 | 0.00% | 0.00 | 0.0% | $0.00 | -- | $0.00 |
| **Combined** | **0** | **--** | **$0.00** | **0.00%** | **0.00** | **0.0%** | **$0.00** | **--** | **$0.00** |

Exit-reason breakdown: none -- no trades were entered on
any coin. Combined equity stays flat at $30,000.00.

## Verdict: the pattern never occurs on 1h crypto

Combined 0 trades, $0.00 net is not a backtest failure
-- it is the finding. The Upside-Gap Two Crows, as
Nison wrote it, is a daily-chart pattern built on
session gaps: the second candle gaps up over the first
candle's close and the crows fade from there. On 24/7
hourly crypto there are no session gaps, and the
literal reading (c2 opens above c1's close and closes
above it while black) occurs 1 time on BTC, 3 on ETH,
and 11 on HYPE in 6,256 bars -- and in none of those
cases do the c1-body and c3 legs line up as well (see
CALIBRATION.md for the full leg-by-leg counts). Even
dropping the c1 body threshold to zero leaves zero
complete patterns.

This is a faithful zero, verified three ways: the
synthetic tests prove the pattern fires on a
hand-built completing sequence and fails on each
failing leg; the leg counts show the data is empty,
not the code; and two looser body-threshold variants
(0.3 x ATR, 0.0 x ATR) also produce zero entries, so
there is no threshold to tune toward. A version of
this idea that could trade on hourly crypto would
need a different c2 definition (e.g. dropping the
hold-above-c1-close requirement, or reading the gap
off the high rather than the close) -- that would be
a different pattern, not a calibration of this one,
and it was not built.

## Mechanism

indicators.py computes SMA(20) and Wilder ATR(14).
signals.py fires short_entry when, in an uptrend
(close above SMA(20)), a white candle with body >=
0.6xATR is followed by a black candle opening above
the first candle's close and closing above it, then a
black candle opening inside the second candle's body
and closing below the second candle's close and at or
below the first candle's close. short_exit fires when
the close crosses above SMA(20). The house 2xATR stop
/ 3xATR trail sit behind the SMA exit, with a 120-bar
max hold. None of it ever engaged -- no entry fired.

Source: Steve Nison, Japanese Candlestick Charting
Techniques (1991), ch. 6. General candlestick-pattern
reference: https://en.wikipedia.org/wiki/Candlestick_pattern

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- Zero trades means zero information about the exit,
  stop, or sizing -- nothing about this run generalizes
  beyond "the entry does not occur".
- The pattern may occur on daily bars, where session
  gaps exist; it was not tested there, and this
  backtest says nothing about the daily timeframe.
- Never tune the shipped config on this window.
