# Volume Spread Analysis — Backtest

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
| BTC | 292 | 36.3% | -539.78 | -0.23 | -25.9% | -1.85 | 0.95 | 3096.22 |
| ETH | 294 | 35.0% | -1944.25 | -1.27 | -28.5% | -6.61 | 0.81 | 2030.63 |
| HYPE | 229 | 37.6% | -1059.22 | -0.67 | -22.1% | -4.63 | 0.88 | 953.66 |
| **Combined** | **815** | **36.2%** | **-3543.26** | **-1.17** | **-23.0%** | **-4.35** | **0.89** | **6080.51** |

Fees: total $6080.51.
Exits: BTC {'stop': 185, 'signal': 107}; ETH {'stop': 186, 'signal': 108}; HYPE {'stop': 165, 'signal': 64}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$26489.75.

## Verdict: LOSER — -$3,543.26 on 815 trades, combined Sharpe -1.17, MaxDD -23.0%.

All three coins lose (BTC -$540, ETH -$1,944, HYPE -$1,059), so
there is no coin disagreement to hide behind: the VSA setups
as specified do not carry an edge on 1h crypto. The win rate
(36.2%) and profit factor (0.89) are both below breakeven, and
gross wins ($27,285) fall short of gross losses ($30,828)
before fees even enter — fees ($6,081) only deepen a loss
that already exists. The exit mix is stop-heavy (536 of 815
trades end on the harness stop / trail, only 279 on the
opposite confirmed setup): confirmed VSA setups reverse
often enough that the 2xATR stop does most of the closing.
The confirmation filter did its job of cutting churn — the
looser alternate in CALIBRATION.md trades nearly twice as
often and loses three times as much — but filtering a
no-edge signal still leaves a no-edge signal. No parameter
was tuned; the spec shipped as written.

## Limitations

- Single ~8.7-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- VSA was designed for daily bars and discretionary tape
  reading; on 1h crypto the "narrow spread / low volume"
  prints are mostly noise, and the confirmation bar often
  arrives after the move it was meant to confirm.
- The 0.5x / 1.5x spread and 1.8x volume thresholds are
  reasonable a priori readings of "narrow / wide / ~2x", but
  they are still choices: the sweep in CALIBRATION.md shows
  the result is sensitive to them without any setting
  producing an edge.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
