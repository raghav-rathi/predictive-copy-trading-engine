# Three River Bottom (long only) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: c1 body >= 0.5xATR with shadow >=
body, hammer c2 probing below c1's low, white c3 closing above
c2's close, all in a decline below SMA(20); exit on close
crossing below SMA(20); 2xATR stop, 3xATR trail, 120-bar max
hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 0 | — | $0.00 | 0.0% | 0.00 | 0.0% | — | — | $0.00 |
| ETH | 1 | 100.0% | +$59.71 | +0.6% | 0.59 | -0.9% | +$59.71 | ∞ | $5.01 |
| HYPE | 1 | 100.0% | +$16.55 | +0.2% | 0.44 | -0.3% | +$16.55 | ∞ | $5.57 |
| **Combined** | **2** | **100.0%** | **+$76.26** | **+0.3%** | **0.70** | **-0.3%** | **+$38.13** | **∞** | **$10.58** |

Exit-reason breakdown: ETH signal 1; HYPE signal 1. Combined:
signal 2, stop 0, max_hold 0. Net % is the final-equity return
($30k combined -> $30,076.26); Net $ is the sum of closed-trade
PnL (the two agree — no open position at the last bar).

The two trades: ETH long entered 2026-10-15 15:00 UTC at
$2,395.80, exited 2026-10-16 16:00 UTC at $2,430.10
(+$59.71, signal exit, 25-bar hold); HYPE long entered
2026-10-24 17:00 UTC at $75.63, exited 2026-10-24 22:00 UTC
at $75.96 (+$16.55, signal exit, 5-bar hold). Both exited on
the SMA(20) cross-below, not the stop.

## Verdict: a "win" that means nothing

Combined +$76.26 on 2 trades (win rate 100%, PF ∞, Sharpe
0.70) is the emptiest possible positive print. Two trades
cannot distinguish edge from luck — the standard error on a
2-trade sample swallows the result whole — and the pattern
fired exactly twice in 18,766 bars. The honest statement is:
the pattern is too rare on 1h crypto to evaluate, let alone
trade. Loosening the binding leg (c1 body 0.5xATR → 0.35xATR)
finds 11 trades and loses -$792.18 (see CALIBRATION.md), so
the rarity is not hiding edge either — it is the only thing
keeping the print green.

Do not trade this. A daily-bar version might fire often
enough to test, but on 1h bars the Three River Bottom is a
curiosity, not a strategy.

## Mechanism

indicators.py computes SMA(20) and Wilder ATR(14), then flags
the three legs over candles i-2, i-1, i: c1 a long black candle
(body >= 0.5xATR, lower shadow >= body), c2 a hammer (body <=
0.35x range, lower shadow >= 2x body, low below c1's low), c3
a white candle (body >= 0.3xATR, close above c2's close), plus
`in_decline` (c1's close below SMA(20)). signals.py fires
long_entry when the pattern completes in a decline and
long_exit on a close crossing below SMA(20). The house 2xATR
stop / 3xATR trail sit behind the SMA exit, with a 120-bar
max hold (never binding in this run). No gap requirement:
crypto trades 24/7.

Source: Steve Nison, *Japanese Candlestick Charting
Techniques* (1991), ch. 6. No URL was supplied for this
source.

## Limitations

- Single ~8.5-month window; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 2 trades is not a sample. Every per-coin and combined
  statistic above (Sharpe 0.70, PF ∞, win rate 100%) is an
  artifact of n=2 and must not be quoted as performance.
- The pattern is defined on daily bars in Nison; this build
  applies it to 1h bars as briefed, which is most of why it
  almost never fires.
- Never tune the shipped config on this window.
