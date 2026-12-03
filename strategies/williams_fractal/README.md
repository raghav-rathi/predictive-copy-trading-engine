# Williams Fractal Breakout

A Bill Williams fractal is a 5-bar pattern: an up fractal has
its middle bar's high strictly above the highs of the two bars
on either side; a down fractal has its middle bar's low
strictly below the lows of the two bars on either side. The
system trades the break of the most recent confirmed fractal
level.

## Rules

- **Fractal:** 5-bar pattern, half-width 2. An up fractal is
  recorded at the confirmation bar (center + 2), never at the
  center bar — the pattern is only known once the two
  right-hand bars have closed, so there is no lookahead.
- **Long entry:** close crosses above the most recent
  confirmed up-fractal high.
- **Short entry:** close crosses below the most recent
  confirmed down-fractal low.
- **Long exit:** close crosses below the most recent confirmed
  down-fractal low (the opposite fractal break).
- **Short exit:** close crosses above the most recent confirmed
  up-fractal high.
- Entries are edge-based: a close merely sitting above the
  last fractal high does not re-enter. A new fractal
  confirming above/below the close can never manufacture a
  cross by itself.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 20 bars (first fractal can confirm at bar 4, plus margin).

All computation is causal: every level on bar i uses OHLC
through bar i only.

## Sources

- Bill Williams fractal, Investopedia:
  https://www.investopedia.com/terms/f/fractal.asp
- Fractals indicator, Trade For Profit:
  https://tradeforprofit.ca/fractals-indicator/

## Files

- `indicators.py` — confirmed up/down fractals + last levels + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_williams_fractal.py` — 17 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/williams_fractal -v
python3 strategies/williams_fractal/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$4,941.94 on 1,143 trades
(combined Sharpe -0.98, MaxDD -25.4%, PF 0.90). BTC and ETH
lose (-$3,316 and -$2,386, PF 0.79/0.85) while HYPE wins
small (+$760, PF 1.04). Fractal breaks on 1h crypto are
mostly false breaks: 927 of 1,143 trades end on the harness
stop/trail and only 216 on the opposite fractal break. See
BACKTEST.md.

Paper only, no live execution.
