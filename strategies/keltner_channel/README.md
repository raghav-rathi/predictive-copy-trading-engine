# Keltner Channel Breakout

A Keltner Channel breakout system (Chester Keltner, popularized by
Linda Raschke): an EMA(20) centerline with bands at +/- 2x ATR(10).
A close above the upper band is a volatility-expansion long; a close
below the lower band is a short. The trade exits when the close comes
back inside the channel, at the centerline.

## Rules

- **Channel:** kc_mid = EMA(20), kc_upper = kc_mid + 2.0 * ATR(10),
  kc_lower = kc_mid - 2.0 * ATR(10) (`strategies/base.py` keltner).
- **Long entry:** close crosses above kc_upper.
- **Short entry:** close crosses below kc_lower.
- **Long exit:** close <= kc_mid (back inside the channel).
- **Short exit:** close >= kc_mid.
- Entries are edge-based (one entry per breakout bar); exits are
  level-based, so a trade closes as soon as price re-enters the
  channel. A close exactly on a band never enters (strict > / <).
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars (EMA(20) needs 20 bars, ATR(10) needs 10).

All computation is causal: every value on bar i uses data through
bar i only.

## Sources

- Chester Keltner / Linda Raschke, Keltner Channel:
  https://www.investopedia.com/terms/k/keltnerchannel.asp
- https://school.stockcharts.com/doku.php?id=technical_indicators:keltner_channels

## Files

- `indicators.py` — EMA(20) centerline, +/- 2x ATR(10) bands + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_keltner_channel.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/keltner_channel/test_keltner_channel.py -q
python3 strategies/keltner_channel/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$2,907.75 on 474 trades
(combined Sharpe -0.88, MaxDD -13.4%, PF 0.87). All three coins
lose (BTC -$1,869, ETH -$638, HYPE -$401); the exit mix is
stop-heavy (406 of 474 trades end on the harness stop/trail, only
68 on the centerline signal exit) — breakouts on 1h crypto mostly
mean-revert into the stop before the centerline exit can trigger.
See BACKTEST.md.

Paper only, no live execution.
