# Relative Vigor Index — Backtest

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
| BTC | 1091 | 31.4% | -7610.30 | -6.88 | -77.0% | -6.98 | 0.57 |
| ETH | 1071 | 32.1% | -6978.47 | -6.25 | -70.7% | -6.52 | 0.60 |
| HYPE | 1085 | 33.7% | -7125.72 | -6.82 | -71.3% | -6.57 | 0.58 |
| **Combined** | **3247** | **32.4%** | **-21714.49** | **-9.11** | **-72.8%** | **-6.69** | **0.58** |

Fees: total $14420.95.
Exits: BTC {'signal': 879, 'stop': 212}; ETH {'signal': 867, 'stop': 204}; HYPE {'signal': 933, 'stop': 152}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$8309.26.

## Verdict: BIG LOSER — -$21,714.49 on 3,247 trades, combined Sharpe -9.11, MaxDD -72.8%.

The worst strategy in batch 54 by a wide margin, and the
loss is uniform: all three coins lose $7,000–$7,600 with
win rates of 31–34%, profit factors of 0.57–0.60, and
Sharpes around -6 to -7. The mechanism is turnover: the
RVI crosses its 4-bar signal line constantly on 1h crypto,
so the system takes 3,247 trades — roughly one every other
bar — and each whipsaw costs fees plus a small adverse move.
The exit mix confirms it (2,679 signal exits vs 568
stops): positions are flipped by the next cross almost
immediately, usually at a small loss. Fees alone are
$14,421, but the gross loss is far larger than the fees,
so this is not a fee story — the signal itself is
anti-predictive at this horizon. No parameter was tuned;
the spec shipped as written, and the alternates in
CALIBRATION.md are still deep losers.

## Limitations

- Single ~8.5-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 3,247 trades with all three coins losing near-identically —
  a robust loser, not a borderline one. The combined end
  equity of $8,309 on $30,000 start is a 72% drawdown.
- The 10-bar smoothing window is short relative to 1h noise,
  so the RVI oscillates around zero and crosses its signal
  on almost every directional wiggle.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
