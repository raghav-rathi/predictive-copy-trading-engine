# Breakaway Pattern (Nison ch. 8) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: 5-candle breakaway, SMA(20)
trend filter and exit; 2xATR stop, 3xATR trail, 120-bar
max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 2 | 100% | +$134.05 | +1.34% | 1.39 | -0.3% | +$67.03 | inf | $17.77 |
| ETH | 1 | 100% | +$32.42 | +0.32% | 1.02 | -0.1% | +$32.42 | inf | $5.86 |
| HYPE | 2 | 100% | +$104.07 | +1.04% | 1.45 | -0.6% | +$52.04 | inf | $10.73 |
| **Combined** | **5** | **100%** | **+$270.55** | **+0.90%** | **2.05** | **-0.2%** | **+$54.11** | **inf** | **$34.36** |

Exit-reason breakdown: BTC signal 2; ETH signal 1; HYPE
signal 2. Combined: signal 5, stop 0, max_hold 0. Net %
is net PnL over starting equity ($10k per coin, $30k
combined; combined end equity $30,270.55).

Per side (shipped run, grouped by side; sizing follows
the shared equity path, so these are attribution, not
standalone runs): shorts 3 trades, 3 wins, net +$166.47
(BTC +$134.05, ETH +$32.42); longs 2 trades, 2 wins,
net +$104.07 (HYPE only). Every trade on every coin won.

The five trades (entry = execution bar, next open after
the pattern completed):

| Coin | Side | Entry (UTC) | Hold | Exit | Net $ |
|---|---|---|---|---|---|
| HYPE | long | 2026-04-12 15:00 | 3 bars | signal | +$67.31 |
| BTC | short | 2026-05-04 06:00 | 5 bars | signal | +$112.79 |
| HYPE | long | 2026-05-07 18:00 | 14 bars | signal | +$36.76 |
| BTC | short | 2026-07-07 19:00 | 3 bars | signal | +$21.26 |
| ETH | short | 2026-07-07 19:00 | 3 bars | signal | +$32.42 |

(BTC and ETH fired the same bearish pattern on the same
bar, 2026-07-07 19:00 UTC -- one correlated event, not
two independent wins.)

## Verdict: a non-result with a positive sign

Combined +$270.55 on 5 trades (win rate 100%, PF inf,
Sharpe 2.05) looks excellent and means almost nothing.
Five trades cannot support an edge claim: a 5-for-5
record at a coin flip is 1/32, and this is one of many
strategies being scored in the same batch, so a
fluke 5-for-5 somewhere in the batch is expected, not
surprising. Gross PnL before the $34.36 of fees is
+$304.91 -- the strategy is profitable before costs
too, but again on five observations. The honest read:
the breakaway as specified is too rare to evaluate on
one 8.5-month window (5 completions in 18,766 bars),
it happened to win all five, and no sizing or
follow-up decision should rest on that. The pattern
did what it is supposed to do mechanically -- every
trade exited on the SMA(20) signal, none on the stop,
holds of 3-14 bars -- but that is a description of
five trades, not evidence.

## Mechanism

indicators.py computes body / body_abs, Wilder ATR(14)
and SMA(20), then flags the 5-candle sequences:
bullish = black c1 >= 0.8 ATR, black c2 gapping down
(open < c1 close) and closing lower, small black c3/c4
(bodies <= 0.5 x c1 body, closes still falling), white
c5 >= 0.6 ATR closing above c2's close, all with the
close below SMA(20); bearish is the mirror.
signals.py maps the flags to entries and exits on
SMA(20) crosses. The house 2xATR stop / 3xATR trail
sit behind the SMA exits, with a 120-bar max hold.

Source: Breakaway pattern, Steve Nison, *Japanese
Candlestick Charting Techniques* (1991), ch. 8 --
https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 5 trades is not a sample: per-coin and per-side splits
  (2/1/2, 3 shorts / 2 longs) are anecdotes, and the
  BTC+ETH pair on 2026-07-07 is one correlated event.
- The gap reading (open below prior close) is the
  documented 24/7 adaptation of Nison's session-gap
  pattern -- see CALIBRATION.md.
- Never tune the shipped config on this window; the
  c5-body diagnostic in CALIBRATION.md is descriptive
  only.
