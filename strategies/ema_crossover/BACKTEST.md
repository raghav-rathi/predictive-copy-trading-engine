# EMA Crossover with Trend Filter — Backtest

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
| BTC | 219 | 32.4% | -1223.64 | -0.67 | -20.1% | -5.59 | 0.87 |
| ETH | 255 | 30.2% | -935.37 | -0.44 | -28.1% | -3.67 | 0.92 |
| HYPE | 216 | 34.7% | +1973.89 | +1.22 | -13.0% | +9.14 | 1.19 |
| **Combined** | **690** | **32.3%** | **-185.12** | **0.04** | **-17.0%** | **-0.27** | **0.99** |

Fees: total $5698.11.
Exits: BTC {'stop': 176, 'signal': 43}; ETH {'stop': 190, 'signal': 65}; HYPE {'stop': 180, 'signal': 36}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$29814.88.

## Verdict: SCRATCH — -$185.12 on 690 trades, combined Sharpe 0.04, MaxDD -17.0%.

The trend filter does its job — the book ends essentially flat
instead of clearly losing — but no edge is demonstrated. The
coins disagree in sign (HYPE wins +$1,974 with PF 1.19 and
Sharpe 1.22; BTC and ETH lose ~$1,000 each), the combined
profit factor is 0.99, and the expectancy is -$0.27 per trade:
a coin flip after fees. The exit mix is the weak point — 546
of 690 trades end on the harness stop / trail and only 144 on
the opposite cross, i.e. the fast/slow cross is too slow an
exit and the stop does most of the closing, usually at a loss.
No parameter was tuned; the spec shipped as written, and the
alternates in CALIBRATION.md are within noise of this result.

## Limitations

- Single ~8.5-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 690 trades with the coins disagreeing in sign — this is a
  no-edge result, not a robust loser or winner. HYPE's win
  alone is not evidence of an edge.
- The first fast/slow cross after the slow EMA's warmup can be
  masked (the cross "happens" while EMA(21) is still NaN);
  warmup 60 bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
