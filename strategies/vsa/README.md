# Volume Spread Analysis

Tom Williams / Wyckoff VSA: a bar's meaning comes from the
combination of its spread (high - low), its volume, and where
it closes within its range. Four canonical setups:

- **No demand** (bearish): up bar, narrow spread, volume lower
  than each of the prior 2 bars. Price rises on a thin range
  while effort falls — nobody is buying.
- **No supply** (bullish): the mirror — down bar, narrow
  spread, volume lower than each of the prior 2 bars.
- **Stopping volume** (bullish): down bar, wide spread, volume
  ~2x the 20-bar average, close in the upper half of the
  range. Sellers pushed hard and buyers absorbed it.
- **Upthrust** (bearish): new 20-bar high, close below the
  bar's midpoint, on above-average volume. A push to new
  highs that fails.

## Rules

- **Narrow spread:** spread < 0.5 x SMA(spread, 20).
- **Wide spread:** spread > 1.5 x SMA(spread, 20).
- **~2x volume:** v > 1.8 x SMA(volume, 20) (stopping volume);
  **high volume:** v > SMA(volume, 20) (upthrust).
- **New high:** high > max(high of prior 20 bars).
- **Long entry:** a bull setup (no-supply or stopping-volume
  bar) on the prior bar AND this bar closes up (c > o).
- **Short entry:** a bear setup (no-demand or upthrust bar)
  on the prior bar AND this bar closes down (c < o).
- **Long exit:** a short entry fires (opposite confirmed setup).
- **Short exit:** a long entry fires.
- A setup bar alone never enters: the next bar must confirm
  in the setup's direction. A setup not confirmed on the
  immediately following bar is dropped, not carried.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars (20-bar averages plus margin).

All computation is causal: every value on bar i uses data
through bar i only.

## Sources

- Volume Spread Analysis (ChartLabs):
  https://chartlabs.io/guides/volume-spread-analysis
- No-demand / no-supply bars (LuxAlgo):
  https://www.luxalgo.com/library/concept/no-demand-no-supply-bars/

## Files

- `indicators.py` — spread/volume averages + four setup flags + ATR(14)
- `signals.py` — confirmation-based entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_vsa.py` — unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/vsa -v
python3 strategies/vsa/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$3,543.26 on 815 trades
(combined Sharpe -1.17, MaxDD -23.0%, PF 0.89). All three
coins lose (BTC -$540, ETH -$1,944, HYPE -$1,059); gross
wins fall short of gross losses before fees, and the exit
mix is stop-heavy (536 of 815 on the stop/trail). The
confirmation filter cuts churn — the looser alternate loses
three times as much — but filtering a no-edge signal still
leaves a no-edge signal. See BACKTEST.md.

Paper only, no live execution.
