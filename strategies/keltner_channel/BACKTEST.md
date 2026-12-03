# Keltner Channel Breakout — Backtest

**Data:** Hyperliquid 1h candles from the local cache
(`data/candles/{BTC,ETH,HYPE}_1h.csv`). Window t in
[1773525600000, 1796306400000) (2026-03-14 22:00 UTC →
2026-12-03 14:00 UTC), duplicates dropped (keep first), filtered to the
window BEFORE indicators. $10k start per coin, 1% risk per trade on the
2xATR stop, 3x leverage cap, 0.045% fee + 0.01% slippage per side,
funding off, max hold 120 bars.

**Bar counts used:** BTC 6328, ETH 6328, HYPE 6326. (HYPE's cache
starts 2 bars into the window.)

## Results (shipped config)

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | Profit factor |
|---|---|---|---|---|---|---|---|
| BTC | 166 | 28.3% | -1869.34 | -1.32 | -24.4% | -11.26 | 0.77 |
| ETH | 152 | 34.9% | -637.87 | -0.35 | -20.3% | -4.20 | 0.90 |
| HYPE | 156 | 34.0% | -400.55 | -0.20 | -16.3% | -2.57 | 0.95 |
| **Combined** | **474** | **32.3%** | **-2907.75** | **-0.88** | **-13.4%** | **-6.13** | **0.87** |

Fees: total $3504.07.
Exits: BTC {'stop': 141, 'signal': 25}; ETH {'stop': 136, 'signal': 16}; HYPE {'stop': 129, 'signal': 27}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$27092.25.

## Verdict: LOSER — -$2,907.75 on 474 trades, combined Sharpe -0.88, MaxDD -13.4%.

All three coins lose with the same signature: win rates in the low
30s, profit factors 0.77–0.95, and a stop-heavy exit mix — 406 of
474 trades end on the harness stop / trail and only 68 on the
centerline signal exit. Breakouts above the 2xATR band on 1h crypto
mostly fail back inside the channel, and the stop (2xATR) is hit
before the centerline exit can close the trade. No parameter was
tuned; the spec shipped as written, and the alternates in
CALIBRATION.md are all losers too.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 474 trades with all three coins losing in the same direction —
  a consistent loser, not a coin flip.
- The first breakout can be masked (the cross "happens" while
  EMA(20) is still NaN); warmup 30 bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
