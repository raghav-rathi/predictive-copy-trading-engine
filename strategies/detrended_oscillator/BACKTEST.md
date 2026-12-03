# Detrended Price Oscillator (DPO) — Backtest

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
| BTC | 471 | 22.7% | -4903.75 | -3.33 | -50.7% | -10.41 | 0.65 |
| ETH | 496 | 23.8% | -3137.73 | -1.74 | -40.0% | -6.33 | 0.81 |
| HYPE | 463 | 25.7% | -716.62 | -0.26 | -29.5% | -1.55 | 0.96 |
| **Combined** | **1430** | **24.1%** | **-8758.10** | **-2.31** | **-34.3%** | **-6.12** | **0.81** |

Fees: total $9895.43.
Exits: BTC {'stop': 238, 'signal': 233}; ETH {'signal': 259, 'stop': 237}; HYPE {'signal': 238, 'stop': 225}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$21241.90.

## Verdict: LOSER — -$8,758.10 on 1,430 trades, combined Sharpe -2.31, MaxDD -34.3%.

The worst result in this batch and a clear loser, not a
scratch. All three coins lose with the same sign (BTC -$4,904,
ETH -$3,138, HYPE -$717), the win rate is 24.1% — the lowest
in the batch — and the combined profit factor is 0.81. The
zero cross is a whipsaw machine on 1h crypto: 1,430 trades,
roughly two per coin per day, each paying ~$6.92 in fees on
average, while the 2xATR stop exits about half the trades at a
loss before the cycle move can develop. The exit mix is nearly
even (700 stop vs 730 signal), so neither the signal exit nor
the stop is rescuing the entries — the entries themselves are
the problem. No parameter was tuned; the spec shipped as
written, and the slower alternate in CALIBRATION.md only
softens the loss by trading less.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,430 trades with all three coins losing in the same direction
  — this is a robust loser on this window, not noise.
- DPO is undefined until bar 30 (SMA(20) shifted 11); warmup 40
  bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
