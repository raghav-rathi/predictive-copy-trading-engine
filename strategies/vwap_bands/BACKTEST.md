# Rolling VWAP Bands — Backtest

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
| BTC | 287 | 34.1% | -2444.63 | -1.44 | -36.0% | -8.52 | 0.79 |
| ETH | 279 | 35.8% | +406.40 | 0.34 | -13.5% | +1.46 | 1.03 |
| HYPE | 277 | 36.1% | +768.02 | 0.53 | -11.3% | +2.77 | 1.06 |
| **Combined** | **843** | **35.3%** | **-1270.21** | **-0.20** | **-12.4%** | **-1.51** | **0.97** |

Fees: total $6521.54.
Exits: BTC {'stop': 220, 'signal': 67}; ETH {'stop': 219, 'signal': 60}; HYPE {'stop': 212, 'signal': 65}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$28729.79.

## Verdict: LOSER (near scratch) — -$1,270.21 on 843 trades, combined Sharpe -0.20, MaxDD -12.4%.

Two of the three coins win small (ETH +$406, HYPE +$768, PF
1.03–1.06) and only BTC loses real money (-$2,445, PF 0.79),
so the combined -$1,270 is mostly a BTC story on a window
where BTC trended down for months. The exit mix is the weak
point: 651 of 843 trades end on the harness stop / trail and
only 192 on the return-to-VWAP signal exit — the exit is so
wide (all the way back to VWAP) that the 2xATR stop usually
fires first, so the momentum thesis rarely gets the full move
it was sized for. The combined profit factor of 0.97 and
expectancy of -$1.51 per trade say no edge is demonstrated.
No parameter was tuned; the spec shipped as written, and the
alternates in CALIBRATION.md are within noise of this result.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 843 trades with two coins winning small and one losing —
  a no-edge result with a BTC-shaped loss, not a robust loser.
- The bands are undefined until bar 46 (VWAP needs 24 bars,
  the deviation std needs 24 valid deviations); warmup 60
  bars covers this in the harness.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
