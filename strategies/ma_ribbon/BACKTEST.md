# Moving Average Ribbon — Backtest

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
| BTC | 206 | 29.6% | -1066.23 | -0.57 | -25.2% | -5.18 | 0.87 |
| ETH | 207 | 30.9% | -842.76 | -0.42 | -26.3% | -4.07 | 0.90 |
| HYPE | 187 | 38.0% | +2105.68 | +1.34 | -9.6% | +11.26 | 1.26 |
| **Combined** | **600** | **32.7%** | **+196.69** | **0.14** | **-16.3%** | **+0.33** | **1.01** |

Fees: total $4622.05.
Exits: BTC {'stop': 161, 'signal': 45}; ETH {'stop': 165, 'signal': 42}; HYPE {'stop': 154, 'signal': 33}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$30196.69.

## Verdict: SCRATCH — +$196.69 on 600 trades, combined Sharpe 0.14, MaxDD -16.3%.

The best result in this batch, and still a scratch: +$197 on
$30k over 8.6 months is $0.33 per trade, a profit factor of
1.01, and a Sharpe of 0.14 — a coin flip after fees. The coins
disagree in sign (HYPE wins +$2,106 with PF 1.26 and Sharpe
1.34; BTC and ETH lose ~$1,000 each), so the combined number
is one coin's win cancelling two coins' losses, not a shared
edge. The exit mix is stop-heavy (480 of 600 trades end on
the harness stop / trail, only 120 on the fast-EMA cross), so
the ribbon-order exit rarely gets to close a trade — the stop
does most of the closing, usually at a loss. No parameter was
tuned; the spec shipped as written, and the alternates in
CALIBRATION.md are within noise of this result.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 600 trades with the coins disagreeing in sign — this is a
  no-edge result, not a robust winner. HYPE's win alone is not
  evidence of an edge.
- The first ordered regime after the slowest EMA's warmup can
  be masked (the ribbon orders while EMA(45) is still NaN);
  warmup 55 bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
