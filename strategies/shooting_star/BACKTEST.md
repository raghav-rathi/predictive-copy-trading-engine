# Shooting Star / Inverted Hammer — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: confirmed star = short, confirmed
inverted hammer = long; 2xATR stop, 3xATR trail, 120-bar max
hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 26 | 23.1% | -$1,080.86 | -10.81% | -2.29 | -11.8% | -$41.57 | 0.23 | $278.37 |
| ETH | 15 | 20.0% | -$556.09 | -5.56% | -1.48 | -6.3% | -$37.07 | 0.27 | $138.22 |
| HYPE | 17 | 29.4% | +$702.15 | +7.02% | 1.32 | -5.8% | +$41.30 | 1.81 | $83.51 |
| **Combined** | **58** | **24.1%** | **-$934.80** | **-3.12%** | **-0.99** | **-5.7%** | **-$16.12** | **0.69** | **$500.10** |

Exit-reason breakdown: BTC stop 21 / signal 5; ETH stop 12 /
signal 3; HYPE stop 16 / signal 1. Combined: stop 49,
signal 9. Net % is the final-equity return ($30k combined
-> $29,065.20); no position was open at the last bar, so Net
$ equals the equity move exactly.

## Verdict: loser -- the pattern does not reverse 1h crypto

Combined -$934.80 on 58 trades (win rate 24.1%, PF 0.69,
Sharpe -0.99) is a clean loser, and the shape of it is the
story: 49 of 58 trades exit on the hard stop and only 9 on
the pattern-level signal exit. The confirmation bar does
not save the trade -- by the time the close confirms below
the star low / above the hammer high, the move is mostly
spent, and the 2xATR stop is hit on the next swing. BTC is
the worst (PF 0.23, Sharpe -2.29, maxDD -11.8%); HYPE is
the only positive coin (+$702, PF 1.81 on 17 trades), which
on a 58-trade loser is what a lucky sub-sample looks like,
not a coin-specific edge. Gross PnL before the $500 of fees
is -$434.70, so this is not a fee story either -- the
pattern loses before costs.

Honest read: on 1h crypto, a shooting star / inverted
hammer with next-bar confirmation is a continuation
signal in disguise more often than a reversal. The
confirmation requirement, which the textbooks insist
on, delays entry past the reversal point on this
timeframe. See CALIBRATION.md: every parameter variant
tested also loses, so there is no nearby config to
rescue -- the pattern as specified does not work here.

## Mechanism

indicators.py computes EMA(50) and Wilder ATR(14).
signals.py flags a pattern candle (small body in the
lower third, upper shadow >= 2x body, lower shadow
<= 0.25x body), splits it by trend context (close
above EMA(50) = shooting star -> short; below =
inverted hammer -> long), and fires the entry on the
next bar only if its close confirms past the pattern
extreme. The pattern extreme is frozen and
forward-filled; the exit fires on a close beyond it.
The house 2xATR stop / 3xATR trail sit behind the
pattern exit, with a 120-bar max hold.

Source: Thomas Bulkowski, Encyclopedia of Candlestick
Charts; Steve Nison, Japanese Candlestick Charting
Techniques (1991) --
https://thepatternsite.com/ShootingStar.html

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 58 trades is a thin sample; the per-coin splits
  (26/15/17) are thinner, and the three coins are not
  independent bets.
- The body-fraction and shadow-ratio thresholds are
  quantified adaptations of a qualitative textbook
  description -- see CALIBRATION.md.
- Never tune the shipped config on this window.
