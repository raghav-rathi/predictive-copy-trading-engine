# Price Channel Breakout

A 20-bar Donchian channel: long when the close breaks above
the highest high of the prior 20 bars, short when it breaks
below the lowest low. The channel is built from the prior 20
bars only — the breakout bar's own high/low never defines the
level it breaks (otherwise a close could never exceed the
channel high). Exits are on the close back through the channel
midpoint: the breakout has retraced halfway back into the
range, so the trade is banked early instead of waiting for a
full round trip to the opposite edge.

## Rules

- **Channel:** 20-bar highest high / lowest low, prior 20 bars
  (shifted 1 bar).
- **Long entry:** close crosses above the 20-bar channel high.
- **Short entry:** close crosses below the 20-bar channel low.
- **Long exit:** close crosses below the channel midpoint.
- **Short exit:** close crosses above the channel midpoint.
- The midpoint exit is the documented choice (see above): the
  opposite channel edge would wait for a full round trip of
  the range.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars (Donchian(20) needs 20 bars, shifted 1 → valid
  from bar 20, plus margin).

All computation is causal: every channel value on bar i uses
bars through i-1 only.

## Sources

- Price Channels (StockCharts, Donchian channel lineage):
  https://school.stockcharts.com/doku.php?id=technical_indicators:price_channels

## Files

- `indicators.py` — 20-bar Donchian channel (shifted 1) + midpoint + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_price_channel.py` — 20 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/price_channel -v
python3 strategies/price_channel/run_backtest.py
```

## Verdict

LOSER, near scratch, on the shipped window: -$1,679.41 on
727 trades (combined Sharpe -0.34, MaxDD -14.2%, PF 0.95).
ETH (-$125.00) and HYPE (-$15.08) are essentially flat while
BTC loses -$1,539.33; the exit mix is stop-heavy (574 of 727
trades end on the stop/trail, only 153 on the midpoint signal),
so breakouts mostly fail before the midpoint exit can bank
them. No edge is demonstrated. See BACKTEST.md.

Paper only, no live execution.
