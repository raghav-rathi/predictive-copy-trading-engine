# Hurst Exponent Regime Filter — Backtest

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
| BTC | 197 | 30.5% | -2462.27 | -1.84 | -27.0% | -12.50 | 0.70 |
| ETH | 197 | 31.5% | -1048.92 | -0.65 | -22.2% | -5.32 | 0.88 |
| HYPE | 176 | 33.5% | +316.21 | +0.31 | -13.7% | +1.80 | 1.04 |
| **Combined** | **570** | **31.8%** | **-3194.99** | **-0.97** | **-15.8%** | **-5.61** | **0.87** |

Fees: total $4449.72.
Exits: BTC {'stop': 164, 'signal': 33}; ETH {'stop': 168, 'signal': 29}; HYPE {'stop': 159, 'signal': 17}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$26805.01.

## Verdict: LOSER — -$3,194.99 on 570 trades, combined Sharpe -0.97, MaxDD -15.8%.

The regime filter does not save the EMA cross. Win rates sit
at 30–34% on every coin, the combined profit factor is 0.87,
and BTC carries most of the loss (Sharpe -1.84). HYPE's
small win (+$316, PF 1.04) is noise on 176 trades. The exit
mix is the weak point — 491 of 570 trades end on the harness
stop / trail and only 79 on the opposite cross, i.e. the EMA
cross is too slow an exit and the stop does most of the
closing, usually at a loss. No parameter was tuned; the spec
shipped as written, and the alternates in CALIBRATION.md are
at best a scratch, not an edge.

## Limitations

- Single ~8.5-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 570 trades with the coins disagreeing in sign — a loser on
  BTC/ETH, not a robust winner anywhere.
- The R/S Hurst estimator is upward-biased at n=100 (random
  walk reads ~0.62 median), so the "trend" regime fires on
  noise more often than the "mean-reversion" regime; the fade
  leg is correspondingly rare.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
