# Williams Fractal Breakout — Backtest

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
| BTC | 389 | 31.9% | -3315.89 | -1.70 | -41.4% | -8.52 | 0.79 |
| ETH | 396 | 31.3% | -2385.83 | -1.06 | -38.8% | -6.02 | 0.85 |
| HYPE | 358 | 36.3% | +759.78 | +0.49 | -20.4% | +2.12 | 1.04 |
| **Combined** | **1143** | **33.1%** | **-4941.94** | **-0.98** | **-25.4%** | **-4.32** | **0.90** |

Fees: total $7883.66.
Exits: BTC {'stop': 316, 'signal': 73}; ETH {'stop': 323, 'signal': 73}; HYPE {'stop': 288, 'signal': 70}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$25020.86.

## Verdict: LOSER — -$4,941.94 on 1,143 trades, combined Sharpe -0.98, MaxDD -25.4%.

Fractal breaks on 1h crypto are mostly false breaks. The
exit mix says it: 927 of 1,143 trades end on the harness stop
/ trail and only 216 on the opposite fractal break, i.e. the
break usually reverses into the stop before the opposite
fractal ever confirms. BTC is the worst coin (Sharpe -1.70,
MaxDD -41.4%); HYPE's small win (+$760, PF 1.04) does not
offset it. No parameter was tuned; the spec shipped as
written, and the alternates in CALIBRATION.md do not rescue
it (the 7-bar variant is a scratch, the 3-bar variant much worse).

## Limitations

- Single ~8.5-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,143 trades with the coins disagreeing in sign — a clear
  loser on BTC/ETH, not a robust winner anywhere.
- Fractal levels are step functions: a level can sit far from
  price for long stretches, so entries cluster after volatile
  bars that print fresh fractals.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
