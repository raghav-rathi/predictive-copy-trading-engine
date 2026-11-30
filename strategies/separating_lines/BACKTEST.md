# Separating Lines (Nison ch. 7, p. 147) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: 2-candle separating lines,
0.1 x ATR same-open tolerance, SMA(20) trend filter and
exit; 2xATR stop, 3xATR trail, 120-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 1 | 0% | -$110.61 | -1.11% | -1.27 | -1.4% | -$110.61 | 0.00 | $10.61 |
| ETH | 1 | 0% | -$108.22 | -1.08% | -1.79 | -1.1% | -$108.22 | 0.00 | $8.22 |
| HYPE | 0 | -- | $0.00 | 0.00% | 0.00 | 0.0% | $0.00 | 0.00 | $0.00 |
| **Combined** | **2** | **0%** | **-$218.83** | **-0.73%** | **-1.57** | **-0.8%** | **-$109.42** | **0.00** | **$18.83** |

Exit-reason breakdown: BTC stop 1; ETH stop 1; HYPE none.
Combined: stop 2, signal 0, max_hold 0. Net % is net PnL
over starting equity ($10k per coin, $30k combined;
combined end equity $29,781.17).

Per side (shipped run, grouped by side; sizing follows
the shared equity path, so these are attribution, not
standalone runs): longs 2 trades, 0 wins, net -$218.83;
shorts 0 trades. Both trades were the same event: a
bullish separating line completed on BTC and ETH on the
same bar, 2026-11-03 16:00 UTC, entered at the next
open, and both hit the 2xATR stop 8 bars later
(2026-11-04 00:00 UTC). Gross PnL before the $18.83 of
fees is -$200.00 -- the two trades lost about $100 each
on the stop, almost exactly the 1% risk per trade the
sizing targets.

## Verdict: a non-result -- the pattern cannot fire on 1h crypto

Combined -$218.83 on 2 trades (win rate 0%, PF 0.00,
Sharpe -1.57) is not evidence that separating lines
fail; it is evidence that they (almost) never occur on
1h bars. The pattern completed twice in 18,766 bars,
both times on the same correlated gap event, and both
trades stopped out at the house stop -- exactly what
two trades from one event look like. The backtest
therefore evaluates nothing about Nison's continuation
hypothesis. The real finding is structural (see
CALIBRATION.md): on continuous bars, c2's open is
(nearly) c1's close, so |c2 open - c1 open| is
(nearly) c1's body -- at least 0.3 x ATR by the body
rule -- while the same-open tolerance allows only
0.1 x ATR. The rule passes only when an inter-bar gap
nearly exactly offsets c1's body, which happened once
per coin in 6,256 bars; doubling the tolerance to
0.2 x ATR changes nothing. On daily bars, where each
session opens fresh, the pattern is well-defined; on
1h crypto it is effectively untestable as specified.
Do not run a variant of this on 1h bars without
redefining what "same open" means -- and that would
be a different pattern.

## Mechanism

indicators.py computes body / body_abs, Wilder ATR(14)
and SMA(20), then flags the 2-candle sequences:
bullish = black c1 with body >= 0.3 x ATR, white c2
opening within 0.1 x ATR of c1's open and closing above
it, with the close above SMA(20); bearish is the
mirror. signals.py maps the flags to entries and exits
on SMA(20) crosses. The house 2xATR stop / 3xATR trail
sit behind the SMA exits, with a 120-bar max hold.

Source: Separating lines, Steve Nison, *Japanese
Candlestick Charting Techniques* (1991), ch. 7, p. 147 --
https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 2 trades is not a sample: the per-coin split (1/1/0)
  and the per-side split (2 longs / 0 shorts) are one
  correlated event, not two independent observations.
- The same-open tolerance (0.1 x ATR) is the documented
  24/7 adaptation of Nison's exact-same-open rule --
  see CALIBRATION.md for why the pattern is
  structurally near-impossible on 1h bars regardless
  of the tolerance.
- Never tune the shipped config on this window; the
  tolerance diagnostic in CALIBRATION.md is
  descriptive only.
