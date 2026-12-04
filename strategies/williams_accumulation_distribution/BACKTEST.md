# Williams Accumulation/Distribution — Backtest

**Data:** Hyperliquid 1h candles from the local cache
(`data/candles/{BTC,ETH,HYPE}_1h.csv`). Window t in
[1773525600000, 1796392800000) (2026-03-14 22:00 UTC →
2026-12-04 14:00 UTC), duplicates dropped (keep first), filtered to the
window BEFORE indicators. $10k start per coin, 1% risk per trade on the
2xATR stop, 3x leverage cap, 0.045% fee + 0.01% slippage per side,
funding off, max hold 120 bars.

**Bar counts used:** BTC 6352, ETH 6352, HYPE 6350. (HYPE's cache
starts 2 bars into the window.)

## Results (shipped config)

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | Profit factor | Fees $ |
|---|---|---|---|---|---|---|---|---|
| BTC | 742 | 21.6% | -6594.20 | -5.09 | -69.8% | -8.89 | 0.55 | 4410.96 |
| ETH | 737 | 22.8% | -4855.33 | -2.95 | -50.1% | -6.59 | 0.73 | 4632.56 |
| HYPE | 725 | 25.9% | -4695.71 | -3.44 | -49.0% | -6.48 | 0.72 | 2578.91 |
| **Combined** | **2204** | **23.4%** | **-16145.24** | **-5.22** | **-54.9%** | **-7.33** | **0.68** | **11622.43** |

Fees: total $11622.43.
Exits: BTC {'signal': 522, 'stop': 220}; ETH {'signal': 502, 'stop': 235}; HYPE {'signal': 544, 'stop': 181}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$13861.30.

## Verdict: BIG LOSER — -$16,145.24 on 2,204 trades, combined Sharpe -5.22, MaxDD -54.9%.

The worst of the batch by a wide margin, and the loss is not a
fee story: gross wins ($33,722) fall far short of gross
losses ($49,867) before the $11,622 of fees. The win rate is
23.4% — roughly one trade in four wins — with a profit
factor of 0.68, and all three coins lose heavily (BTC
-$6,594, ETH -$4,855, HYPE -$4,696). The BTC equity curve
falls 69.8% peak-to-trough. The failure mode is visible in
the exit mix: 1,568 of 2,204 trades end on the signal exit
(the oscillator crossing back), only 636 on the stop. The
WAD oscillator whipsaws across zero on 1h crypto — it
crosses, the strategy enters, and the oscillator crosses
straight back for a small loss, over and over. The EMA(20)
filter does not save it: price can sit above its EMA while
the oscillator flips sign repeatedly in a range. A
price-only cumulative indicator built for daily bars, traded
on hourly crosses, is a churn machine here. No parameter
was tuned; the spec shipped as written, and the alternates
in CALIBRATION.md are all large losers too.

## Limitations

- Single ~8.7-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- WAD is price-only by design (no volume), so on 1h crypto it
  has no way to distinguish a genuine accumulation turn from
  an hourly wobble — and the oscillator form amplifies every
  wobble into a cross.
- The 13-bar SMA and 20-bar EMA are the a priori spec values;
  the sweep shows slower settings lose less but still lose
  badly, so no setting rescues the idea on this window.
- 2,204 trades at a 23.4% win rate is a systematic
  wrong-way signal, not bad luck: the entries are
  anti-correlated with the next move often enough to matter.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
