# Triple Exponential Moving Average (TEMA) — Backtest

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
| BTC | 172 | 29.7% | -2122.40 | -1.70 | -24.6% | -12.34 | 0.72 |
| ETH | 169 | 31.4% | -1117.01 | -0.70 | -23.7% | -6.61 | 0.87 |
| HYPE | 159 | 39.6% | +1533.34 | +1.11 | -12.3% | +9.64 | 1.22 |
| **Combined** | **500** | **33.4%** | **-1706.06** | **-0.51** | **-14.6%** | **-3.41** | **0.93** |

Fees: total $3839.22.
Exits: BTC {'stop': 121, 'signal': 51}; ETH {'stop': 135, 'signal': 34}; HYPE {'stop': 127, 'signal': 32}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$28293.94.

## Verdict: LOSER — -$1,706.06 on 500 trades, combined Sharpe -0.51, MaxDD -14.6%.

The closest to scratch in batch 54, but still a loser with no edge
demonstrated: the coins disagree in sign (HYPE wins +$1,533 with
PF 1.22 and Sharpe 1.11; BTC and ETH lose ~$2,100 and ~$1,100),
the combined profit factor is 0.93 and expectancy -$3.41 per
trade. The exit mix is stop-heavy — 383 of 500 trades end on the
harness stop / trail and only 117 on the opposite TEMA cross —
so even TEMA's faster response is not fast enough an exit on 1h
crypto: by the time fast crosses back, price has usually already
hit the 2xATR stop. No parameter was tuned; the spec shipped as
written. One alternate in CALIBRATION.md is slightly profitable
but within noise of this result.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 500 trades with the coins disagreeing in sign — a no-edge
  result, not a robust loser. HYPE's win alone is not evidence
  of an edge.
- The first fast/slow cross after the slow TEMA's warmup can be
  masked (the cross "happens" while TEMA(50) is still NaN);
  warmup 320 bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
