# Wilder Swing Index (ASI Breakout) — Backtest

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
| BTC | 301 | 36.2% | -214.84 | 0.01 | -23.1% | -0.71 | 0.98 | 3177.89 |
| ETH | 308 | 37.7% | +1162.58 | 0.67 | -19.4% | +3.77 | 1.08 | 2554.26 |
| HYPE | 292 | 39.0% | +2561.23 | 1.28 | -15.8% | +8.77 | 1.17 | 1708.03 |
| **Combined** | **901** | **37.6%** | **+3508.96** | **0.80** | **-12.1%** | **+3.89** | **1.08** | **7440.19** |

Fees: total $7440.19.
Exits: BTC {'stop': 272, 'signal': 29}; ETH {'stop': 279, 'signal': 29}; HYPE {'stop': 268, 'signal': 24}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$33455.41 (closed-trade net +$3508.96 less $53.55 unrealized loss on
positions still open at the window end).

## Verdict: MODEST WIN — +$3,508.96 on 901 trades, combined Sharpe 0.80, MaxDD -12.1%.

The only net-positive strategy of the three in this batch, but
a modest one: +$3,509 on $30k over 8.7 months is $3.89 per
trade, profit factor 1.08, Sharpe 0.80. The coins disagree in
sign (HYPE +$2,561 and ETH +$1,163 carry a BTC scratch of
-$215), so the win is concentrated in one coin, not a shared
edge. The exit mix is stop-heavy (819 of 901 trades end on the
harness stop / trail, only 82 on the ASI swing-reversal exit):
the ASI breakout gets the direction right often enough to pay,
but the swing-reversal exit rarely gets to close a trade before
the stop does. No parameter was tuned; the spec shipped as
written, and the alternates in CALIBRATION.md bracket this
result on both sides.

## Limitations

- Single ~8.7-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 901 trades with the coins disagreeing in sign and PF 1.08 —
  this is a small positive, not a demonstrated robust edge.
  HYPE's win alone is not evidence of an edge.
- T = 3 x ATR(14) is a documented stand-in for Wilder's limit
  move (crypto has none); a different T rescales ASI but does
  not change SI signs or breakout timing.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
