# Double Bottom (Bulkowski W-pattern reversal) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 4xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: long on the first close above the
neckline within 40 bars of the second bottom; exit on a close
below the second-bottom low or above neckline + pattern
height; 4xATR stop, 3xATR trail, 240-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 29 | 41.4% | +$86.64 | +0.87% | 0.27 | -4.2% | +$2.99 | 1.10 | $213.20 |
| ETH | 36 | 47.2% | +$111.18 | +1.11% | 0.33 | -2.9% | +$3.09 | 1.11 | $173.29 |
| HYPE | 19 | 31.6% | -$506.60 | -5.07% | -2.43 | -6.0% | -$26.66 | 0.29 | $52.51 |
| **Combined** | **84** | **41.7%** | **-$308.78** | **-1.03%** | **-0.50** | **-2.4%** | **-$3.68** | **0.88** | **$439.01** |

Exit-reason breakdown: BTC stop 20 / signal 9; ETH stop 21 /
signal 15; HYPE stop 15 / signal 4. Combined: stop 56,
signal 28, max_hold 0. All 28 signal exits are target hits
(close above neckline + pattern height); the bottom-break
leg fired zero times -- the 4xATR stop sits at about the
same distance as the pattern bottom and triggers intrabar
first, and a >2% break of the bottom invalidates the
pattern and clears the level (see README.md). Net $ / Net %
are closed-trade figures. End equity is $29,686.72
($30k -> $29,686.72, -$313.28); the -$4.50 gap vs the
closed-trade net is unrealized mark-to-market on positions
still open at the final bar (BTC -$2.18, ETH -$2.32,
HYPE $0.00).

## Verdict: a loser, not a near-miss

Combined -$308.78 on 84 trades (win rate 41.7%, PF 0.88,
Sharpe -0.50) is a small, clean loss. BTC and ETH are
essentially flat (+$87 and +$111 on 29 and 36 trades --
noise around zero), and HYPE carries the whole loss
(-$507 on 19 trades, PF 0.29, Sharpe -2.43). Gross PnL
before the $439 of fees is +$130.23, so fees are not the
story either: the pattern simply does not pay on 1h
crypto in this window. The 56 stop-outs vs 28 target hits
say the neckline breakouts being bought are more often
false breaks that roll back to the stop than genuine
reversals that reach the projection.

Honest read: the double bottom as specified is a
reasonable-looking setup that loses a little. The per-coin
split (BTC/ETH flat, HYPE bad) is consistent with no edge
plus HYPE-specific noise in a 19-trade sample. Do not size
on this; see CALIBRATION.md for why no parameter variant
rescues it.

## Mechanism

indicators.py computes Wilder ATR(14). signals.py detects
swing lows as new 10-bar lows, pairs two lows within 2%
and >= 10 bars apart whose rebound peak clears 1.5xATR,
requires a rejection close on the second bottom, and fires
long_entry on the first close above the neckline within 40
bars. long_exit fires on a close below the second-bottom
low or above the projected target. The house 4xATR stop /
3xATR trail sit behind the signal exits, with a 240-bar
max hold (never fired).

Source: Thomas Bulkowski, Encyclopedia of Chart Patterns
(2nd ed.); Investopedia --
https://www.investopedia.com/terms/d/doublebottom.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 84 trades is a thin sample; the per-coin splits
  (29/36/19) are thinner, and the three coins are not
  independent bets.
- The pattern stop leg of the exit never fired (see
  above): the effective stop is the 4xATR harness stop,
  not the textbook second-bottom stop.
- Never tune the shipped config on this window.
