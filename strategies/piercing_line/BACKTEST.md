# Bullish Piercing Line (Nison) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-58 window ms `[1773525600000, 1796652000000)`
(2026-03-14 22:00 UTC → 2026-12-07 14:00 UTC exclusive, last
bar 2026-12-07 13:00 UTC): 6,424 bars BTC/ETH, 6,422 HYPE.
Funding not modeled (fully offline run).
**Sizing:** 1% equity risk per trade on the 1.5xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.
**Config:** long-only; 1.5xATR hard stop, 24-bar max hold, no
target, no trail.

## Results — taker model (0.045% fee + 0.01% slippage per side, 11bp round trip)

| Coin | Trades | Win% | Gross $ | Net $ | Net % | Sharpe | MaxDD | Expectancy $ | Net bp/trade | Gross bp/trade | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 1 | 100.0% | +$41.61 | +$26.58 | +0.27% | 0.20 | -1.7% | +$26.58 | +19.5 | +30.5 | inf | $15.03 |
| ETH | 1 | 0.0% | -$7.47 | -$18.12 | -0.18% | -0.14 | -1.7% | -$18.12 | -18.7 | -7.7 | 0.00 | $10.65 |
| HYPE | 3 | 33.3% | +$300.64 | +$280.09 | +2.80% | 0.60 | -6.8% | +$93.36 | +130.6 | +141.6 | 2.16 | $20.55 |
| **Combined** | **5** | **40.0%** | **+$334.78** | **+$288.55** | **+0.96%** | **0.52** | **-2.4%** | **+$57.71** | **+78.5** | **+89.5** | **2.11** | **$46.24** |

## Results — maker-with-haircut model (0.015% fee + 0.03% slippage per side, 9bp round trip)

| Coin | Trades | Win% | Gross $ | Net $ | Net % | Sharpe | MaxDD | Expectancy $ | Net bp/trade | Gross bp/trade | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 1 | 100.0% | +$41.61 | +$29.31 | +0.29% | 0.23 | -1.7% | +$29.31 | +21.5 | +30.5 | inf | $12.30 |
| ETH | 1 | 0.0% | -$7.47 | -$16.18 | -0.16% | -0.12 | -1.7% | -$16.18 | -16.7 | -7.7 | 0.00 | $8.71 |
| HYPE | 3 | 33.3% | +$300.59 | +$283.77 | +2.84% | 0.61 | -6.8% | +$94.59 | +132.6 | +141.6 | 2.18 | $16.82 |
| **Combined** | **5** | **40.0%** | **+$334.74** | **+$296.90** | **+0.99%** | **0.54** | **-2.4%** | **+$59.38** | **+80.5** | **+89.5** | **2.16** | **$37.83** |

(Gross differs by $0.05 on HYPE between the two models because
position sizing is a fraction of equity, so the equity path --
which depends on fees -- feeds back into later trade sizes.
Same signals, same entries, same exits in both models.)

Exit-reason breakdown (both models, identical): BTC max_hold 1;
ETH max_hold 1; HYPE stop 2 / max_hold 1. Combined: stop 2,
max_hold 3, signal 0 (there is no pattern exit by design).
No position was open at the last bar, so Net $ equals the
equity move exactly ($30,000 -> $30,288.55 taker /
$30,296.90 maker).

Signal frequency: 5 long_entry signals in 19,270 bars -- 1
on BTC, 1 on ETH, 3 on HYPE -- and every signal became a
trade (no signal was skipped by warmup or by an open
position). The pattern fires about once per 3,854 bars, i.e.
roughly once per 5 months of 1h bars per coin.

## Verdict: net positive on 5 trades -- statistically meaningless, and too rare to be a program

Combined +$288.55 taker / +$296.90 maker on 5 trades (win
rate 40.0%, PF 2.11/2.16, Sharpe 0.52/0.54, maxDD -2.4%) is
net positive in dollars and the per-trade gross edge
(+89.5bp/trade) clears the ledger's >15bp taker cost hurdle
arithmetically -- but with n=5 none of that means anything.
One trade is the entire BTC sample; one trade is the entire
ETH sample; HYPE's +$280 rests on 3 trades, two of which hit
the stop. A single additional loser would flip the combined
result. The Sharpe and PF figures are decorations on five
observations, not estimates.

The real finding is the frequency: the textbook piercing
line -- gap down below the prior low AND reclaim above the
prior body midpoint -- almost never prints on 1h crypto
bars. Five signals in ~8.7 months across three coins is not
a tradeable program; it is a curiosity. The 1.5xATR stop and
the 24-bar time exit did their jobs (2 stops, 3 time exits,
no blowouts), but they had almost nothing to protect.

Honest read: do NOT graduate this strategy, do NOT loosen
the definition to manufacture frequency (that would be
tuning the pattern to this window), and do NOT cite the
+89.5bp/trade gross edge as a qualification -- it is a
5-trade average. The piercing line belongs in the ledger as
a documented negative on frequency: a real candlestick
reversal that is too rare at 1h to carry a book. See
CALIBRATION.md for the frequency arithmetic and why the
definition must stay as shipped.

## Mechanism

indicators.py computes Wilder ATR(14). signals.py identifies
the piercing line on bar i: the prior bar is a long red body
(close < open, body >= 0.5x range, range >= 0.5x ATR(14)
through the prior close) and the current bar opens below the
prior low and closes above the midpoint of the prior body and
above its own open. The entry fires on bar i and executes at
bar i+1's open. There is no short side and no pattern exit;
exits are the 1.5xATR hard stop and the 24-bar max hold.

Source: Steve Nison, Japanese Candlestick Charting
Techniques (1991) --
https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_piercing_line

## Limitations

- Five trades. Every aggregate statistic above is
  uninterpretable at this sample size; the per-coin splits
  (1/1/3) are single observations, not results.
- Single ~8.7-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- The result is HYPE-concentrated (3 of 5 trades, all of
  the net) and the two max-hold exits on BTC/ETH show the
  time exit, not the pattern, deciding the trade.
- The pattern is too rare to matter at 1h; on shorter
  timeframes it would fire more often but the ledger's
  sub-1h-hold evidence says that direction is worse, not
  better. Never tune the shipped config on this window.
