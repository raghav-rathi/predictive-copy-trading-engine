# Z-Score Mean Reversion — Backtest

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
| BTC | 394 | 41.6% | -6265.55 | -5.36 | -63.6% | -15.90 | 0.53 |
| ETH | 377 | 41.1% | -6494.58 | -5.13 | -65.8% | -17.23 | 0.53 |
| HYPE | 384 | 44.3% | -4228.67 | -3.22 | -46.8% | -11.01 | 0.70 |
| **Combined** | **1155** | **42.3%** | **-16988.80** | **-6.00** | **-57.5%** | **-14.71** | **0.59** |

Fees: total $6062.45.
Exits: BTC {'stop': 227, 'signal': 167}; ETH {'stop': 229, 'signal': 148}; HYPE {'stop': 206, 'signal': 178}.
Combined Sharpe / MaxDD are computed on the summed $30k
three-coin equity curve (each coin's curve reindexed to the union of
timestamps, forward-filled, leading gaps at $10k). Combined end equity
$12,984.39.

## Verdict: LOSER — -$16,988.80 on 1,155 trades, combined Sharpe -6.00, MaxDD -57.5%.

The plain +/-2 sigma z-score loses decisively on all three coins
(PF 0.53–0.70, win rate ~42%). The +/-2 levels are exactly the
Bollinger band edges, so this is the same trade as
bollinger_reversion with slightly different timing — and it
loses by almost the same amount (-$16,989 vs -$17,012 on the
older window). The exit (return to the mean) is too slow: 662
of 1,155 trades end on the harness stop rather than the signal
exit, i.e. price keeps running through the stretch instead of
reverting. In a strongly trending window (BTC fell from ~$71k
to the low-$60ks with sharp downdrafts) fading a -2 sigma move
is catching a falling knife. No parameter was tuned; the spec
shipped as written, and the alternates in CALIBRATION.md lose too.

## Limitations

- Single ~8.6-month crypto window, heavily trending down in its
  second half; funding unmodeled; next-bar-open execution vs
  idealized entry.
- 1,155 trades is a large sample and the three coins agree in
  sign — this is a robust loser, not a borderline one.
- Entries/exits are level-based (every bar beyond +/-2 / at/past
  0), per the spec; see CALIBRATION.md.
- Never tune the shipped parameters on this window.

Paper only, no live execution.
