# Price Channel Breakout — Backtest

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
| BTC | 244 | 32.4% | -1539.33 | -0.81 | -25.2% | -6.31 | 0.85 |
| ETH | 229 | 33.2% | -125.00 | 0.04 | -17.5% | -0.55 | 0.99 |
| HYPE | 254 | 37.0% | -15.08 | 0.11 | -18.7% | -0.06 | 1.00 |
| **Combined** | **727** | **34.3%** | **-1679.41** | **-0.34** | **-14.2%** | **-2.31** | **0.95** |

Fees: total $5444.17.
Exits: BTC {'stop': 193, 'signal': 51}; ETH {'stop': 184, 'signal': 45}; HYPE {'stop': 197, 'signal': 57}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$28343.67.

## Verdict: LOSER (near scratch) — -$1,679.41 on 727 trades, combined Sharpe -0.34, MaxDD -14.2%.

Two of the three coins are flat to the dollar (ETH -$125,
HYPE -$15, both PF 0.99–1.00) and only BTC loses real money
(-$1,539, PF 0.85), so the combined -$1,679 is mostly a BTC
story on a window where BTC trended down for months. The
exit mix is the weak point: 574 of 727 trades end on the
harness stop / trail and only 153 on the midpoint signal exit
— breakouts on 1h crypto usually reverse into the stop before
price ever comes back to the midpoint, so the documented
midpoint exit rarely gets to do its job. The combined profit
factor of 0.95 and expectancy of -$2.31 per trade say no edge
is demonstrated. No parameter was tuned; the spec shipped as
written, and neither alternate in CALIBRATION.md improves on
it.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 727 trades with two coins flat and one losing — a no-edge
  result with a BTC-shaped loss, not a robust loser.
- The first breakout after the channel's warmup can be masked
  (the break "happens" while the channel is still NaN);
  warmup 30 bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
