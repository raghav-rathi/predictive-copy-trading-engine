# Kalman Filter Trend Following — Backtest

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
| BTC | 218 | 27.1% | -2641.85 | -2.07 | -29.3% | -12.12 | 0.67 |
| ETH | 214 | 29.4% | -942.61 | -0.59 | -23.2% | -4.40 | 0.89 |
| HYPE | 213 | 36.2% | +277.98 | +0.29 | -14.8% | +1.31 | 1.03 |
| **Combined** | **645** | **30.9%** | **-3306.48** | **-1.11** | **-16.9%** | **-5.13** | **0.87** |

Fees: total $4956.44.
Exits: BTC {'stop': 126, 'signal': 92}; ETH {'stop': 122, 'signal': 92}; HYPE {'stop': 119, 'signal': 94}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$26693.52.

## Verdict: LOSER — -$3,306.48 on 645 trades, combined Sharpe -1.11, MaxDD -16.9%.

The Kalman filter is a smoother, and a smoother crossed
with its own SMA is a lagging trigger: by the time the
filter crosses, the fast part of the move is over, and the
price-cross exit then hands back what is left. BTC is the
worst coin (win rate 27.1%, PF 0.67, Sharpe -2.07); HYPE's
small win (+$278, PF 1.03) is noise on 213 trades. Unlike
the other batch-54 strategies the exit mix is balanced (367
stop / 278 signal), so the loss is in the entries, not the
exit timing. No parameter was tuned; the spec shipped as
written, and the alternates in CALIBRATION.md are worse.

## Limitations

- Single ~8.5-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 645 trades with the coins disagreeing in sign — a loser on
  BTC/ETH, not a robust winner anywhere.
- Q and R are fixed in absolute price units; the steady-state
  gain is scale-free, but the transient response differs
  slightly by coin (documented in CALIBRATION.md).
- Never tune the shipped parameters on this window.

Paper only, no live execution.
