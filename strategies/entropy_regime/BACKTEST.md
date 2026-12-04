# Permutation Entropy Regime Filter — Backtest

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
| BTC | 0 | 0.0% | 0.00 | 0.00 | 0.0% | 0.00 | 0.00 | 0.00 |
| ETH | 0 | 0.0% | 0.00 | 0.00 | 0.0% | 0.00 | 0.00 | 0.00 |
| HYPE | 0 | 0.0% | 0.00 | 0.00 | 0.0% | 0.00 | 0.00 | 0.00 |
| **Combined** | **0** | **0.0%** | **0.00** | **0.00** | **0.0%** | **0.00** | **0.00** | **0.00** |

Fees: total $0.00.
Exits: BTC {}; ETH {}; HYPE {}.
Combined end equity $30000.00 (no trades taken).

## Verdict: FLAT — 0 trades on all three coins, $0.00.

This is not a bug: the strategy ran correctly and took no
trades because its gate never opened. Normalized permutation
entropy on 1h crypto log returns sits at mean 0.936 (median
0.938) on all three coins and never drops below 0.834 — the
0.75 entry threshold is never reached on a single bar in
8.7 months. There were 111–118 EMA(12)/EMA(26) crosses per
coin waiting behind the gate, and none of them fired. The
0.75 threshold comes from the source article's (daily-scale,
equity) context; on hourly crypto returns the market reads as
essentially random by this measure at every hour, so a
structured-regime gate set at 0.75 is a permanently closed
door. The result is honest and informative: the regime filter
as specced cannot trade this market at this timescale. The
sweep in CALIBRATION.md shows what it would take to open the
gate — and that opening it does not reveal an edge either
(the gate-off EMA-cross-only alternate is a $76 scratch,
PF 1.00).

## Limitations

- Single ~8.7-month crypto window; funding unmodeled.
- The 0.75 / 0.85 thresholds were taken from the source as
  written and never calibrated to hourly crypto PE levels
  (which live in 0.83–0.99). A threshold that never fires is
  not a test of the EMA-cross entries — it is a test of the
  threshold, and the threshold failed.
- PE is computed on log returns with ties broken by position;
  a different return definition (e.g. close-to-close vs
  high/low range) would shift PE levels, but not by the ~0.19
  needed to reach 0.75.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
