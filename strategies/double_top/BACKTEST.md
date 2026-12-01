# Double Top (M-pattern) short — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: short on neckline break after a
confirmed double top; 2xATR stop, 3xATR trail, 120-bar max
hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 36 | 33.3% | -$690.26 | -6.90% | -1.10 | -9.3% | -$19.17 | 0.68 | $362.43 |
| ETH | 41 | 22.0% | -$642.59 | -6.43% | -0.72 | -14.0% | -$15.67 | 0.73 | $330.23 |
| HYPE | 31 | 38.7% | +$278.61 | +2.79% | 0.51 | -7.3% | +$8.99 | 1.18 | $155.51 |
| **Combined** | **108** | **30.6%** | **-$1,054.24** | **-3.51%** | **-0.76** | **-8.9%** | **-$9.76** | **0.83** | **$848.17** |

Exit-reason breakdown: BTC stop 29 / signal 7; ETH stop 33 /
signal 8; HYPE stop 21 / signal 10. Combined: stop 83,
signal 25. Net % is the final-equity return ($30k combined
-> $28,945.76); no position was open at the last bar, so Net
$ equals the equity move exactly.

## Verdict: loser -- the neckline break does not follow through on 1h crypto

Combined -$1,054.24 on 108 trades (win rate 30.6%, PF 0.83,
Sharpe -0.76) is a loser on the largest sample of any
pattern in this batch, and the shape of it is the story:
83 of 108 trades exit on the hard stop and only 25 on the
pattern-level signal exit (target or invalidation). The
neckline break on 1h crypto is more often a liquidity
sweep that reclaims than the start of a measured move --
the pattern-height target is rarely reached before the
2xATR stop is hit on the way back up. HYPE is the only
positive coin (+$279, PF 1.18 on 31 trades), which on a
108-trade loser is what a lucky sub-sample looks like,
not a coin-specific edge. Gross PnL before the $848 of
fees is -$206.07, so this is not a fee story either --
the pattern loses before costs, and the fees roughly
quadruple the damage.

Honest read: the double top as specified -- 10-bar
fractal tops within 2%, 1.5xATR trough, rejection at
the second top, neckline-break entry -- fires often
enough (108 trades) to be judged, and the judgement is
negative. The 5-bar confirmation lag means the entry
comes after the sharpest part of the break, and the
measured-move target is too far for 1h noise to
reach reliably. See CALIBRATION.md: every parameter
variant tested also loses, so there is no nearby
config to rescue -- the pattern as specified does not
work here.

## Mechanism

indicators.py computes Wilder ATR(14). signals.py runs
a single deterministic pass: it confirms 10-bar
fractal pivot highs with a 5-bar lag, arms a double
top when two pivots match within 2% (>= 10 bars
apart, trough >= 1.5xATR deep, rejection candle at
the second top), and fires short_entry on the first
close below the neckline after arming. The pattern
height projected down is the target and the second
top is the invalidation level; both are frozen at
entry and short_exit fires on a close beyond either.
The house 2xATR stop / 3xATR trail sit behind the
pattern exits, with a 120-bar max hold.

Source: Thomas Bulkowski, Encyclopedia of Chart
Patterns; Investopedia, "Double Top" --
https://www.investopedia.com/terms/d/doubletop.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 108 trades is the largest pattern sample in this batch
  but still thin, and the three coins are not
  independent bets.
- The 5-bar confirmation lag is a property of the
  fractal detector: the second top is only known 5 bars
  after it prints, so entries are systematically late
  relative to the break.
- The hard stop is 2xATR rather than "above the second
  top" -- see README.md.
- Never tune the shipped config on this window.
