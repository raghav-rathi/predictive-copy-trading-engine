# Slow Stochastic Crossover — Backtest

**Data:** Hyperliquid 1h candles from the local cache
(`data/candles/{BTC,ETH,HYPE}_1h.csv`). Window t in
[1773525600000, 1796220000000) (2026-03-14 22:00 UTC →
2026-12-02 14:00 UTC), duplicates dropped (keep first), filtered to the
window BEFORE indicators. $10k start per coin, 1% risk per trade on the
2xATR stop, 3x leverage cap, 0.045% fee + 0.01% slippage per side,
funding off, max hold 120 bars.

**Bar counts used:** BTC 6304, ETH 6304, HYPE 6302. (HYPE's cache
starts 2 bars into the window.)

## Results (shipped config)

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | Profit factor |
|---|---|---|---|---|---|---|---|
| BTC | 335 | 28.1% | -3430.23 | -2.98 | -38.0% | -10.24 | 0.65 |
| ETH | 293 | 34.1% | -2399.34 | -2.10 | -26.4% | -8.19 | 0.74 |
| HYPE | 430 | 29.5% | -5158.62 | -4.98 | -52.1% | -12.00 | 0.53 |
| **Combined** | **1058** | **30.3%** | **-10988.19** | **-4.62** | **-37.6%** | **-10.39** | **0.63** |

Fees: total $6640.72.
Exits: BTC {'signal': 248, 'stop': 87}; ETH {'signal': 205, 'stop': 88}; HYPE {'signal': 329, 'stop': 101}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$19,011.81.

## Verdict: LOSER — -$10,988.19 on 1,058 trades, combined Sharpe -4.62, MaxDD -37.6%.

The slow-stochastic crossover loses on all three coins in this
window: win rate 28–34%, profit factor 0.53–0.74. Most trades
(782 of 1,058) end on the signal exit — the opposite cross —
which means the strategy is mostly chopping in and out as %K
oscillates around %D, and each round trip pays the 0.045% fee
plus slippage (fees alone are $6,640.72, over half the loss).
The oversold/overbought filter does not rescue it: a cross out
of <20 / >80 still fires repeatedly in a trending market, and
the exit cross comes too late to keep the move. No parameter
was tuned; the spec shipped as written, and the alternates in
CALIBRATION.md lose too.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,058 trades is a large sample and the three coins agree in
  sign — this is a robust loser, not a borderline one.
- The entry requires the cross AND the extreme level on the
  same bar, per the spec; see CALIBRATION.md.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
