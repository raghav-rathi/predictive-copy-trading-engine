# Vortex Indicator (Confirmed Cross) — Backtest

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
| BTC | 628 | 29.0% | -5143.47 | -3.31 | -54.1% | -8.19 | 0.69 |
| ETH | 650 | 32.8% | -463.85 | -0.07 | -26.9% | -0.71 | 0.98 |
| HYPE | 577 | 31.0% | -840.37 | -0.23 | -21.7% | -1.46 | 0.95 |
| **Combined** | **1855** | **30.9%** | **-6447.69** | **-1.36** | **-27.5%** | **-3.48** | **0.89** |

Fees: total $13429.07.
Exits: BTC {'signal': 357, 'stop': 271}; ETH {'signal': 372, 'stop': 278}; HYPE {'signal': 308, 'stop': 269}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$23,603.65.

## Verdict: LOSER — -$6,447.69 on 1,855 trades, combined Sharpe -1.36, MaxDD -27.5%.

The confirmed Vortex cross loses on every coin, though ETH and
HYPE are close to breakeven (PF 0.98 / 0.95) and BTC (-$5,143,
PF 0.69) does most of the damage. The win rate is only 30.9% —
Vortex crosses on 1h crypto fire into chop and the trend rarely
follows through far enough to cover the 2xATR stop plus fees
($13,429 of fees on $6,448 of net loss: gross trading was roughly
breakeven before costs). The confirmation helps a little vs the
plain cross (see CALIBRATION.md) but does not create an edge.
No parameter was tuned; the spec shipped as written, and the
alternates in CALIBRATION.md lose too.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,855 trades is a large sample and the three coins agree in
  sign — this is a robust loser, not a borderline one.
- The entry requires the crossing line to be rising; the exit is
  the plain opposite cross, per the spec; see CALIBRATION.md.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
