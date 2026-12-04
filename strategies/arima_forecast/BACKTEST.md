# ARIMA(5,1,0) Forecast Direction — Backtest

**Data:** Hyperliquid 1h candles from the local cache
(`data/candles/{BTC,ETH,HYPE}_1h.csv`). Window t in
[1773525600000, 1796392800000) (2026-03-14 22:00 UTC →
2026-12-04 14:00 UTC), duplicates dropped (keep first), filtered to the
window BEFORE indicators. $10k start per coin, 1% risk per trade on the
2xATR stop, 3x leverage cap, 0.045% fee + 0.01% slippage per side,
funding off, max hold 120 bars.

**Bar counts used:** BTC 6352, ETH 6352, HYPE 6350. (HYPE's cache
starts 2 bars into the window.)

## Results (shipped config)

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | Profit factor | Fees $ |
|---|---|---|---|---|---|---|---|---|
| BTC | 457 | 38.9% | -4227.60 | -4.72 | -46.3% | -9.25 | 0.55 | 3101.06 |
| ETH | 655 | 37.6% | -4841.46 | -4.63 | -51.9% | -7.39 | 0.62 | 3577.13 |
| HYPE | 913 | 43.2% | -5438.61 | -5.40 | -54.5% | -5.96 | 0.64 | 2964.39 |
| **Combined** | **2025** | **40.4%** | **-14507.66** | **-7.03** | **-49.8%** | **-7.16** | **0.61** | **9642.57** |

Fees: total $9642.57.
Exits: BTC {'signal': 390, 'stop': 67}; ETH {'signal': 557, 'stop': 98}; HYPE {'signal': 796, 'stop': 117}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$15482.32 (closed-trade net -$14507.66 less $10.02 unrealized loss on
positions still open at the window end).

## Verdict: LOSER — -$14,507.66 on 2,025 trades, combined Sharpe -7.03, MaxDD -49.8%.

The worst strategy of the three in this batch, and the loss is
not a fee story: fees are $9,643, but gross losses exceed
gross wins by far more than that (PF 0.61) — the strategy
loses on price, not on costs. All three coins lose heavily
and in the same direction, so this is a shared failure, not
one coin's bad luck. The exit mix tells the story: 1,743 of
2,025 trades end on the forecast-sign-change signal exit, only
282 on the stop. The ARIMA forecast flips sign constantly, so
positions are opened on a forecast that reverses within a few
bars and closed at a small loss, over and over — 2,025 trades
of churn. This is the tildalice caveat confirmed empirically:
a 1-step ARIMA forecast mostly tracks the last value and
carries no usable directional edge on 1h crypto returns, and
the EMA(50) confirmation does not save it. No parameter was
tuned; the spec shipped as written, and the alternates in
CALIBRATION.md lose too, just less badly.

## Limitations

- Single ~8.7-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 2,025 trades with all three coins losing and PF 0.61 — a
  clear no-edge result. Do not trade this.
- The OLS fit uses a tiny ridge (1e-8 of mean diagonal scale)
  to stay solvable on near-constant return windows; the ridge
  is far too small to affect the fit, and the loss is not a
  numerical artifact.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
