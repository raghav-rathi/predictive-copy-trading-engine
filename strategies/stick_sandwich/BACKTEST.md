# Stick Sandwich (Nison bullish reversal) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: long on pattern completion, exit
on a close below the matched-close support; 2xATR stop,
3xATR trail, 120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 10 | 30.0% | +$460.40 | +4.60% | 1.22 | -3.4% | +$46.04 | 3.45 | $93.74 |
| ETH | 4 | 25.0% | +$165.44 | +1.65% | 0.68 | -1.6% | +$41.36 | 2.05 | $28.48 |
| HYPE | 13 | 15.4% | -$5.35 | -0.05% | 0.00 | -3.9% | -$0.41 | 0.99 | $53.96 |
| **Combined** | **27** | **22.2%** | **+$620.49** | **+2.07%** | **1.01** | **-1.6%** | **+$22.98** | **1.79** | **$176.18** |

Exit-reason breakdown: BTC stop 5 / signal 5; ETH stop 3 /
signal 1; HYPE stop 4 / signal 8 / max_hold 1. Combined:
stop 12, signal 14, max_hold 1. Net % is the final-equity
return ($30k combined -> $30,620.49); no position was open
at the last bar, so Net $ equals the equity move exactly.

## Verdict: net positive, on 27 trades -- do not mistake it for an edge

Combined +$620.49 on 27 trades (win rate 22.2%, PF 1.79,
Sharpe 1.01) is the first net-positive Nison pattern in
this batch, but the shape of it is the warning: 6 winners
carry 21 losers, and the PF of 1.79 comes from a few
large winners, not a reliable hit rate. Gross PnL before
the $176 of fees is +$796.67, so this is not a fee story
-- it is a small-sample story. BTC (+$460, PF 3.45) does
most of the work on 10 trades; HYPE is flat (-$5 on 13
trades, PF 0.99) and ETH is 4 trades. Any one of the 6
winners turning into a loser flips the combined figure.

The exits split nearly evenly (14 signal exits vs 12
stops), so the matched-close support exit is doing real
work -- it is not a stop-dominated result. The 120-bar
max hold fired exactly once.

Honest read: the pattern as specified is rare (27
entries in ~8.5 months across three coins) and the
positive print is too thin to size on. It is a "not a
loser" result, not a green light. See CALIBRATION.md
for why the match tolerance drives everything and why
the 0.2-tolerance reading (+$1,147) must not be chased.

## Mechanism

indicators.py computes SMA(20) and Wilder ATR(14).
signals.py fires long_entry when, in a decline (close
below SMA(20)), a black candle with body >= 0.5xATR is
followed by a white candle closing above the first
candle's body midpoint and then a black candle closing
within 0.1xATR of the first candle's close. The c1
close is frozen as `stick_sandwich_support` and
forward-filled; long_exit fires when the close crosses
below it. The house 2xATR stop / 3xATR trail sit
behind the support exit, with a 120-bar max hold.

Source: Steve Nison, Japanese Candlestick Charting
Techniques (1991) --
https://therighttrader.com/learn/candlestick-patterns/stick-sandwich

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 27 trades is a very thin sample; the per-coin splits
  (10/4/13) are thinner, and the three coins are not
  independent bets.
- The result is sensitive to the 0.1 x ATR match
  tolerance, which is an adaptation (textbook matching
  closes are exact) rather than part of the original
  pattern -- see CALIBRATION.md.
- Never tune the shipped config on this window.
