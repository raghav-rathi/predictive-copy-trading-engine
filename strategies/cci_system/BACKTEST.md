# CCI +/-100 Breakout (Thrust) — Backtest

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
| BTC | 598 | 24.4% | -5865.12 | -4.99 | -59.4% | -9.81 | 0.57 |
| ETH | 594 | 27.4% | -4774.06 | -3.33 | -49.4% | -8.04 | 0.65 |
| HYPE | 584 | 31.2% | -1757.09 | -1.00 | -21.9% | -3.01 | 0.88 |
| **Combined** | **1776** | **27.6%** | **-12396.28** | **-3.84** | **-41.8%** | **-6.98** | **0.71** |

Fees: total $10834.41.
Exits: BTC {'signal': 435, 'stop': 163}; ETH {'signal': 426, 'stop': 168}; HYPE {'signal': 460, 'stop': 124}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$17603.72.

## Verdict: LOSER — -$12,396.28 on 1,776 trades, combined Sharpe -3.84, MaxDD -41.8%.

CCI thrust fails decisively on 1h crypto in this window: all
three coins lose, win rates 24.4–31.2%, profit factor 0.57–0.88.
The signal exit (CCI falling back inside the level) does most
of the exiting — 1,321 of 1,776 trades end on the signal, only
455 on the stop — so the exits work as designed, but the
entries do not: a CCI push through +100 in this window is
usually a late spike into a downdraft that reverses before the
trade can pay, and the 2xATR stop plus fees grind the book
down. HYPE loses least (PF 0.88) but still loses. No parameter
was tuned; the spec shipped as written, and the alternates in
CALIBRATION.md lose too.

## Limitations

- Single ~8.5-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,776 trades is a large sample and the three coins agree in
  sign — this is a robust loser, not a borderline one.
- The entry is the crossing bar only; a CCI that stays beyond
  the level does not re-enter.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
