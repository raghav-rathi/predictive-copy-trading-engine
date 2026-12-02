# CCI +/-100 Breakout (Thrust)

Donald Lambert's CCI(20) breakout system: a push of the
Commodity Channel Index through +100 is upside momentum thrust
(a long breakout), a push through -100 is downside thrust (a
short breakout). The trade exits when CCI falls back inside
the level — the thrust has faded.

## Rules

- **CCI(20):** typical price TP = (h + l + c) / 3; CCI =
  (TP - SMA(20) of TP) / (0.015 * mean absolute deviation of
  TP over 20 bars). NaN until 20 bars; 0 when the mean
  deviation is 0 (flat window).
- **Long entry:** CCI crosses above +100.
- **Short entry:** CCI crosses below -100.
- **Long exit:** CCI crosses back below +100.
- **Short exit:** CCI crosses back above -100.
- Entries and exits are edge-based (the crossing bar only) —
  a CCI that stays beyond the level does not re-enter.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 40 bars.

This is the breakout reading of CCI, distinct from the other
CCI systems in the repo: `cci_zero_cross` trades the zero-line
cross with an SMA(50) filter, and `cci_extreme` enters on the
RETURN through +/-100 and exits at zero. Here the crossing OF
the level is the trade.

## Sources

- Donald Lambert, Commodity Channel Index; StockCharts
  ChartSchool, "Commodity Channel Index (CCI)":
  https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/commodity-channel-index-cci

## Files

- `indicators.py` — CCI(20) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_cci_system.py` — 24 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/cci_system/test_cci_system.py -q
python3 strategies/cci_system/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$12,396.28 on 1,776 trades
(combined Sharpe -3.84, MaxDD -41.8%). Buying CCI thrust
above +100 in a downtrending window buys into downdrafts that
keep extending; the 24.4–31.2% win rates say the thrust
rarely follows through on 1h crypto. See BACKTEST.md.

Paper only, no live execution.
