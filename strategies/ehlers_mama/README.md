# MESA Adaptive Moving Average (MAMA/FAMA)

MESA Adaptive Moving Average + FAMA (John Ehlers, "MESA
Adaptive Moving Averages", Technical Analysis of Stocks &
Commodities, Sep 2001): a Hilbert transform measures the
dominant cycle's phase advance per bar, and the moving-average
rate adapts to it — fast when the cycle turns quickly, slow
when it turns slowly. FAMA is the slower companion average.
The trade is the MAMA/FAMA cross.

## Rules

- **Input price:** P = (H+L)/2 (median price, Ehlers' default).
- **Smooth:** WMA-4 of P: (4P + 3P[1] + 2P[2] + P[3]) / 10.
- **Hilbert chain:** detrender, in-phase and quadrature
  components from the (0.0962, 0.5769, -0.5769, -0.0962) FIR
  at lags 0/2/4/6, scaled by (0.075*Period[1] + 0.54).
- **Period:** homodyne discriminator, 360 / phase advance in
  degrees, rate-limited to [0.67x, 1.5x] of the prior period,
  clamped to [6, 50], smoothed 0.2/0.8.
- **Phase:** atan2(Q2, I2) in degrees; DeltaPhase =
  Phase[1] - Phase, floored at 1 degree.
- **Alpha:** clamp(0.5 / DeltaPhase, 0.05, 0.5).
- **MAMA:** Alpha*P + (1-Alpha)*MAMA[1].
- **FAMA:** 0.5*Alpha*MAMA + (1-0.5*Alpha)*FAMA[1].
- **Long entry:** MAMA crosses above FAMA, first bar only
  (edge-based).
- **Short entry:** MAMA crosses below FAMA, first bar only.
- **Long exit:** MAMA crosses below FAMA (the short-entry bar).
- **Short exit:** MAMA crosses above FAMA (the long-entry bar).
- Always-in flip system: the exit of one side is the entry of
  the other, so the harness flips the position on the same bar
  (exit at bar i+1 open, then entry at bar i+1 open).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 120 bars (covers the period-estimate ramp-up).

All computation is causal: every value on bar i uses prices
through bar i only. All angles are in degrees, following
Ehlers' EasyLanguage.

## Sources

- MESA Adaptive Moving Averages (Ehlers, 2001):
  https://docs.wickra.org/Indicators/Indicator-Mama
- John Ehlers, Rocket Science for Traders (MAMA/FAMA chapter).

## Files

- `indicators.py` — full Hilbert chain + MAMA/FAMA + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_ehlers_mama.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/ehlers_mama -v
python3 strategies/ehlers_mama/run_backtest.py
```

## Verdict

NET POSITIVE but thin: +$1,550.88 combined on 676 trades
(Sharpe 0.50, MaxDD -11.0%, PF 1.05). HYPE carries it
(+$2,057.88, PF 1.20); ETH adds +$612.42 (PF 1.06); BTC loses
-$1,119.43 (PF 0.89). Both legs contribute (longs +$825.57,
shorts +$725.31) — the only strategy of the three whose short
leg is net-positive. See BACKTEST.md for the honest caveats.
One window, three coins, no walk-forward — do not read this as
a validated edge.

Paper only, no live execution.
