# Know Sure Thing (KST) Oscillator — Backtest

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
| BTC | 590 | 25.3% | -7318.51 | -7.20 | -73.4% | -12.40 | 0.48 |
| ETH | 574 | 28.4% | -5358.98 | -4.11 | -60.4% | -9.34 | 0.67 |
| HYPE | 568 | 31.2% | -292.43 | -0.02 | -17.5% | -0.51 | 0.98 |
| **Combined** | **1732** | **28.2%** | **-12969.93** | **-3.99** | **-45.8%** | **-7.49** | **0.73** |

Fees: total $10293.72.
Exits: BTC {'signal': 388, 'stop': 202}; ETH {'signal': 373, 'stop': 201}; HYPE {'signal': 392, 'stop': 176}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$17030.07.

## Verdict: LOSER — -$12,969.93 on 1,732 trades, combined Sharpe -3.99, MaxDD -45.8%.

A heavy loser driven by churn: 1,732 trades on 6,328 bars is a new
trade every ~4 bars. The KST/signal cross whipsaws constantly on
1h crypto — KST is a sum of four ROCs, so every hourly wiggle moves
it across its 9-bar signal line — and each round trip pays the
0.045% fee + 0.01% slippage both ways ($10,294 in fees alone).
Win rates in the high 20s and profit factors of 0.48–0.67 on BTC
and ETH show the crosses carry no directional information at this
resolution; HYPE alone is near scratch (PF 0.98), which is not
evidence of an edge. No parameter was tuned; the spec shipped as
written, and the alternates in CALIBRATION.md all lose by similar
amounts.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,732 trades with BTC and ETH losing heavily — a structural
  loser, not a coin flip. The KST cross needs smoothing (the
  textbook version smooths each ROC before weighting) or a
  longer signal line before it can work at 1h resolution; that
  would be a different spec, not a parameter tweak.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
