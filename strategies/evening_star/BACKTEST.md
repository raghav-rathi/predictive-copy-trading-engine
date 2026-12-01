# Evening Star (Bulkowski bearish reversal) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: short on pattern completion, exit
on a close above the star's high; 2xATR stop, 3xATR trail,
120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 15 | 13.3% | -$371.76 | -3.72% | -0.95 | -5.0% | -$24.78 | 0.58 | $143.93 |
| ETH | 24 | 37.5% | -$142.09 | -1.42% | -0.22 | -5.0% | -$5.92 | 0.87 | $210.25 |
| HYPE | 33 | 24.2% | -$939.39 | -9.39% | -1.73 | -13.1% | -$28.47 | 0.47 | $145.45 |
| **Combined** | **72** | **26.4%** | **-$1,453.24** | **-4.84%** | **-1.58** | **-6.1%** | **-$20.18** | **0.61** | **$499.62** |

Exit-reason breakdown: BTC stop 8 / signal 6 / max_hold 1;
ETH stop 17 / signal 7; HYPE stop 25 / signal 8. Combined:
stop 50, signal 21, max_hold 1. Net % is the final-equity
return ($30k combined -> $28,546.76); no position was open
at the last bar, so Net $ equals the equity move exactly.

## Verdict: a loser on all three coins -- the worse half of the pair

Combined -$1,453.24 on 72 trades (win rate 26.4%, PF 0.61,
Sharpe -1.58) is the worse of the two star patterns: every
coin loses, and HYPE (-$939, PF 0.47, maxDD -13.1%) does
most of the damage on 33 trades. BTC's 13.3% win rate on
15 trades is the thinnest hit rate in the pair. Gross PnL
before the $500 of fees is -$953.62, so fees are not the
story -- the pattern itself loses before costs.

The exit mix mirrors the Morning Star: 50 of 72 trades
end on the hard stop, only 21 on the star-high signal
exit. Shorting a top after a 3-candle pause does not pay
on this window -- the uptrend that qualifies the pattern
keeps running through the short. The 120-bar max hold
fired exactly once (BTC).

Honest read: the Evening Star as specified is a losing
bearish-reversal signal on this window, worse than its
bullish mirror. Do not size on it. See CALIBRATION.md
for why the body-multiplier sensitivity does not rescue
it (0.6 tightens the loss to -$869 but stays negative).

## Mechanism

indicators.py computes EMA(50) and Wilder ATR(14).
signals.py fires short_entry when, in an uptrend (close
above EMA(50)), a green candle with body >= 0.5xATR is
followed by a small-bodied star opening above the first
candle's close and then a red candle closing at least
past the first candle's body midpoint. The star's high
is frozen as `evening_star_resistance` and
forward-filled; short_exit fires when the close crosses
above it. The house 2xATR stop / 3xATR trail sit behind
the star-high exit, with a 120-bar max hold.

Source: Bulkowski, thepatternsite.com --
https://thepatternsite.com/eveningstar.html

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 72 trades is a workable sample for a loss verdict, but
  the per-coin splits (15/24/33) are thinner, and the
  three coins are not independent bets.
- The dropped gap requirement is an adaptation (textbook
  Evening Stars gap above c1) rather than part of the
  original pattern -- see CALIBRATION.md.
- Never tune the shipped config on this window.
