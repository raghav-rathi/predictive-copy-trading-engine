# Volume Spike (Bulkowski / Williams climax reversal) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: fade confirmed climaxes, exit on a
close beyond the climax extreme or on an opposite climax;
2xATR stop, 3xATR trail, 120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 29 | 34.5% | -$695.39 | -6.95% | -1.12 | -8.1% | -$23.98 | 0.58 | $349.37 |
| ETH | 45 | 44.4% | -$246.37 | -2.46% | -0.26 | -8.3% | -$5.47 | 0.89 | $364.35 |
| HYPE | 35 | 37.1% | +$746.55 | +7.47% | 1.08 | -6.6% | +$21.33 | 1.45 | $153.77 |
| **Combined** | **109** | **39.4%** | **-$195.21** | **-0.65%** | **-0.11** | **-5.2%** | **-$1.79** | **0.97** | **$867.49** |

Exit-reason breakdown: BTC stop 26 / signal 3; ETH stop 39 /
signal 6; HYPE stop 25 / signal 10. Combined: stop 90,
signal 19, no max-hold or target exits. Net % is the
final-equity return ($30k combined -> $29,804.79); no
position was open at the last bar, so Net $ equals the
equity move exactly.

## Verdict: a loser that is barely a loser

Combined -$195.21 on 109 trades (win rate 39.4%, PF 0.97,
Sharpe -0.11) is essentially breakeven before the $867 of
fees: gross PnL before fees is +$672.28, so the strategy's
edge, if any, is entirely consumed by trading costs. The
shape is the warning: 90 of 109 exits are hard stops and
only 19 are signal exits, so the climax-extreme invalidation
rarely gets to do its job -- the 2xATR stop fires first.
HYPE (+$747, PF 1.45, Sharpe 1.08) is the only positive
coin and the only one where signal exits reach double
digits (10 of 35); BTC (-$695, PF 0.58) and ETH (-$246,
PF 0.89) both lose. A 109-trade sample with a PF of 0.97
is not an edge hiding in noise; it is a fade that does
not pay on 1h crypto in this window.

Honest read: fading volume climaxes on 1h crypto loses
about what it costs to trade. The one encouraging split
(HYPE, where the fade actually worked) is 35 trades on
the most trending coin of the three -- the opposite of
where a mean-reversion fade should shine -- which reads
more like variance than mechanism. See CALIBRATION.md
for why the stricter readings (vol 3.0x, range 2.0x)
print positive and why neither should be chased.

## Mechanism

indicators.py computes vol_ma20 (SMA(20) of volume),
range_med20 (20-bar median bar range) and Wilder
ATR(14). signals.py marks a climax bar (volume >=
2.5x its average AND range >= 1.5x its median range),
classifies it by close location (down bar closing in
the upper half = selling climax; up bar closing in
the lower half = buying climax), and fires the fade
entry on the next bar only if that bar closes beyond
the climax midpoint. The climax extreme is frozen at
the entry-signal bar (`volume_spike_long_level` /
`volume_spike_short_level`); long_exit / short_exit
fire on a close beyond it or on an opposite confirmed
climax. The house 2xATR stop / 3xATR trail sit behind
the signal exit, with a 120-bar max hold.

Sources: Thomas N. Bulkowski, Encyclopedia of Chart
Patterns / 7 Chart Patterns (volume climax); Tom
Williams, Master the Markets (VSA climax) --
https://thepatternsite.com/VolumeStudy.html

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 109 trades is a workable sample but the per-coin splits
  (29/45/35) are thinner, and the three coins are not
  independent bets.
- The result is stop-dominated (90 stops vs 19 signal
  exits): the 2xATR stop, not the climax logic, decides
  most trades, so the backtest measures the stop as much
  as the pattern.
- Never tune the shipped config on this window.
