# On-Balance Volume Trend System

An On-Balance Volume trend system (Joseph Granville): OBV accumulates
signed volume — +volume when the close rises, -volume when it falls.
A rising OBV with price above SMA(20) is a long; a falling OBV with
price below SMA(20) is a short. The trade exits when the OBV
direction flips.

## Rules

- **OBV:** cumulative sum of sign(close change) * volume; 0 on an
  unchanged close, 0 on the first bar (no prior close).
- **Long entry:** OBV direction flips to rising (obv_dir crosses to
  +1) AND close > SMA(20).
- **Short entry:** OBV direction flips to falling (obv_dir crosses
  to -1) AND close < SMA(20).
- **Long exit:** OBV direction is falling (obv_dir == -1).
- **Short exit:** OBV direction is rising (obv_dir == +1).
- Entries are edge-based (the flip bar only); exits are level-based,
  so a trade closes as soon as OBV turns against it. An unchanged
  close (obv_dir == 0) is neither an entry nor an exit.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 25 bars (SMA(20) needs 20 bars, plus margin).

All computation is causal: every value on bar i uses closes/volumes
through bar i only.

## Sources

- Joseph Granville, On-Balance Volume:
  https://school.stockcharts.com/doku.php?id=technical_indicators:on_balance_volume_obv

## Files

- `indicators.py` — OBV, OBV direction, SMA(20) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_obv_system.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/obv_system/test_obv_system.py -q
python3 strategies/obv_system/run_backtest.py
```

## Verdict

CATASTROPHIC LOSER on the shipped window: -$24,606.85 on 4,986
trades (combined Sharpe -11.81, MaxDD -82.8%, PF 0.55). OBV
direction flips on nearly every 1h bar in noisy crypto, so the
system churns — a trade every ~4 bars, 25.6% win rate, $17,769 in
fees alone. All three coins lose heavily (BTC -$9,098, ETH -$8,676,
HYPE -$6,833). The raw OBV-direction flip is far too noisy a
trigger at 1h resolution. See BACKTEST.md.

Paper only, no live execution.
