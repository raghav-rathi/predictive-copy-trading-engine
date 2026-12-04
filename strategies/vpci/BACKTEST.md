# Volume Price Confirmation Indicator — Backtest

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
| BTC | 533 | 39.0% | -4101.95 | -3.22 | -45.8% | -7.70 | 0.64 | 4133.19 |
| ETH | 570 | 38.2% | -3611.88 | -2.30 | -45.6% | -6.34 | 0.73 | 3705.22 |
| HYPE | 497 | 42.1% | -3133.41 | -2.33 | -32.3% | -6.30 | 0.73 | 2089.47 |
| **Combined** | **1600** | **39.7%** | **-10847.25** | **-3.71** | **-37.7%** | **-6.78** | **0.71** | **9927.88** |

Fees: total $9927.88.
Exits: BTC {'signal': 388, 'stop': 145}; ETH {'signal': 391, 'stop': 179}; HYPE {'signal': 368, 'stop': 129}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$19152.75.

## Verdict: LOSER — -$10,847.25 on 1,600 trades, combined Sharpe -3.71, MaxDD -37.7%.

All three coins lose by similar amounts (BTC -$4,102, ETH
-$3,612, HYPE -$3,133), so the failure is shared, not a
single coin's bad stretch. The win rate (39.7%) looks
respectable next to the batch's other losers, but the profit
factor is 0.71: winners are much smaller than losers.
Gross wins ($25,962) fall well short of gross losses
($36,809) before fees, and the $9,928 of fees deepen a loss
that already exists. The exit mix is signal-heavy (1,147 of
1,600 trades end on the signal exit, only 453 on the stop):
VPCI crosses its signal line, the trade is entered, and the
cross reverses for a small loss — the volume-confirmation
crossover whipsaws on 1h crypto much like a fast MACD
cross. The VPR/VM multipliers do not rescue it: scaling the
signal by short-term volume confirmation adds variance
without adding edge. No parameter was tuned; the spec
shipped as written, and the alternates in CALIBRATION.md
are all losers too.

## Limitations

- Single ~8.7-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- VPCI was designed for daily bars; on 1h crypto the
  VWMA(20)-vs-SMA(20) gap flips sign constantly, and the
  signal line (itself a volume-weighted average of a noisy
  series) lags just enough to enter after the move.
- The sign condition on entries (VPCI > 0 for longs) filters
  some crosses, but the exits have no sign condition, so
  positions still close on every minor cross-back.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
