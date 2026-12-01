# Morning Star (Bulkowski bullish reversal) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: long on pattern completion, exit
on a close below the star's low; 2xATR stop, 3xATR trail,
120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 18 | 38.9% | +$262.06 | +2.62% | 0.52 | -6.6% | +$14.56 | 1.31 | $212.32 |
| ETH | 30 | 30.0% | -$771.48 | -7.71% | -1.38 | -8.4% | -$25.72 | 0.53 | $201.03 |
| HYPE | 33 | 30.3% | -$250.65 | -2.51% | -0.36 | -5.4% | -$7.60 | 0.83 | $161.26 |
| **Combined** | **81** | **32.1%** | **-$760.08** | **-2.53%** | **-0.68** | **-4.6%** | **-$9.38** | **0.81** | **$574.62** |

Exit-reason breakdown: BTC stop 14 / signal 4; ETH stop 22 /
signal 8; HYPE stop 24 / signal 9. Combined: stop 60,
signal 21, max_hold 0. Net % is the final-equity return
($30k combined -> $29,239.92); no position was open at the
last bar, so Net $ equals the equity move exactly.

## Verdict: a loser -- the pattern does not pay on 1h crypto

Combined -$760.08 on 81 trades (win rate 32.1%, PF 0.81,
Sharpe -0.68) is a clean loss, and the shape of it is the
warning: 60 of 81 trades end on the hard stop, only 21 on
the star-low signal exit. The pattern fires often enough
(81 entries in ~8.5 months across three coins) that this
is not a small-sample fluke -- it is a systematic loser.
BTC is the only positive coin (+$262 on 18 trades, PF
1.31) and even there 14 of 18 trades hit the stop. ETH
(-$771, PF 0.53) and HYPE (-$251, PF 0.83) both lose.
Gross PnL before the $575 of fees is -$185.46, so fees
are not the story either -- the pattern itself loses
before costs.

The stop-dominated exit mix (74% stops) says the
star-low exit is too slow to matter: by the time the
close breaks the star's low, the 2xATR stop has usually
already fired. The 120-bar max hold never fired.

Honest read: the Morning Star as specified is a losing
reversal signal on this window. Do not size on it. See
CALIBRATION.md for why the body-multiplier sensitivity
does not rescue it (0.6 tightens the loss to -$334 but
stays negative).

## Mechanism

indicators.py computes EMA(50) and Wilder ATR(14).
signals.py fires long_entry when, in a downtrend (close
below EMA(50)), a red candle with body >= 0.5xATR is
followed by a small-bodied star opening below the first
candle's close and then a green candle closing at least
past the first candle's body midpoint. The star's low is
frozen as `morning_star_support` and forward-filled;
long_exit fires when the close crosses below it. The
house 2xATR stop / 3xATR trail sit behind the star-low
exit, with a 120-bar max hold.

Source: Bulkowski, thepatternsite.com --
https://thepatternsite.com/morningstar.html

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 81 trades is a workable sample for a loss verdict, but
  the per-coin splits (18/30/33) are thinner, and the
  three coins are not independent bets.
- The dropped gap requirement is an adaptation (textbook
  Morning Stars gap below c1) rather than part of the
  original pattern -- see CALIBRATION.md.
- Never tune the shipped config on this window.
