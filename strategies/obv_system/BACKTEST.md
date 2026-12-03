# On-Balance Volume Trend System — Backtest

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
| BTC | 1640 | 23.9% | -9098.37 | -12.31 | -91.4% | -5.55 | 0.46 |
| ETH | 1687 | 22.8% | -8675.53 | -9.66 | -87.8% | -5.14 | 0.52 |
| HYPE | 1659 | 30.1% | -6832.95 | -6.41 | -70.2% | -4.12 | 0.66 |
| **Combined** | **4986** | **25.6%** | **-24606.85** | **-11.81** | **-82.8%** | **-4.94** | **0.55** |

Fees: total $17768.56.
Exits: BTC {'signal': 1452, 'stop': 188}; ETH {'signal': 1518, 'stop': 169}; HYPE {'signal': 1565, 'stop': 94}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$5364.38.

## Verdict: CATASTROPHIC LOSER — -$24,606.85 on 4,986 trades, combined Sharpe -11.81, MaxDD -82.8%.

The worst batch-54 result by a wide margin, and the mechanism is
visible in the trade count: 4,986 trades on 6,328 bars is a new
trade every ~4 bars. OBV direction flips on nearly every 1h bar —
hourly closes alternate up/down constantly — so the system enters
on one flip and exits on the next, paying the 0.045% fee + 0.01%
slippage both ways each time. Fees alone are $17,769; even before
fees the win rate (25.6%) and profit factor (0.55) show the flips
carry no directional information at this resolution. All three
coins lose heavily and in the same way. No parameter was tuned;
the spec shipped as written, and the alternates in CALIBRATION.md
are equally catastrophic — the SMA length is irrelevant when the
flip itself is the problem.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 4,986 trades with all three coins losing heavily — a structural
  loser, not a coin flip. The OBV flip needs smoothing (e.g. an
  OBV moving average or a multi-bar confirmation) before it can
  work at 1h resolution; that would be a different spec, not a
  parameter tweak.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
