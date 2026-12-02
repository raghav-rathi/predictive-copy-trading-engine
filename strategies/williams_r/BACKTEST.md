# Williams %R — Backtest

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
| BTC | 551 | 43.9% | -6887.90 | -5.98 | -69.3% | -12.50 | 0.56 |
| ETH | 518 | 44.0% | -5024.36 | -3.47 | -50.7% | -9.70 | 0.73 |
| HYPE | 592 | 48.8% | -4939.71 | -3.52 | -53.9% | -8.34 | 0.73 |
| **Combined** | **1661** | **45.7%** | **-16851.96** | **-5.82** | **-56.5%** | **-10.15** | **0.68** |

Fees: total $8386.99.
Exits: BTC {'stop': 310, 'signal': 241}; ETH {'stop': 285, 'signal': 233}; HYPE {'stop': 298, 'signal': 294}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$13,152.07.

## Verdict: LOSER — -$16,851.96 on 1,661 trades, combined Sharpe -5.82, MaxDD -56.5%.

Williams %R loses on all three coins in this window. The win
rate (43.9–48.8%) is the best of the batch's oscillator
strategies so far, but the profit factor (0.56–0.73) shows the
average loss outweighs the average win by a wide margin. The
exit mix tells the story: 893 of 1,661 trades end on the
harness stop rather than the signal exit — %R reaches the
opposite extreme (-20 / -80) too slowly, so price runs through
the 2xATR stop first. In a trending window, "turning out of
oversold" is usually just a pause in the downtrend, not a
reversal. No parameter was tuned; the spec shipped as written,
and the alternates in CALIBRATION.md lose too.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,661 trades is a large sample and the three coins agree in
  sign — this is a robust loser, not a borderline one.
- Entries are edge-based (a cross of -80 / -20), exits are
  level-based (reaching the opposite extreme), per the spec;
  see CALIBRATION.md.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
