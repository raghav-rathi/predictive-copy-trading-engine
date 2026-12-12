# trend_regime_gate (batch 63)

EMA(200)-aligned entry gating of the registry winners
(day_of_week_effect + hammer): longs only above the 1h EMA(200),
shorts only below, read causally on the signal bar. Same gate
shape as batch 62's volatility gate, different regime axis.

**Verdict: FAIL.** Gated expectancy $30.88 vs ungated $30.92
(not >), net retention 42.4% (<50%), trade retention 42.5%
(≥40%). The two underlyings pull opposite ways: hammer is
strongly trend-aligned ($56.87 aligned vs $19.65 anti expectancy),
day_of_week_effect is anti-aligned ($22.90 vs $37.84) — combined,
trend alignment is a wash. Unlike the vol gate, do not deploy a
combined trend gate; a hammer-only trend filter is a new
pre-registration needing OOS data.

Run: `python3 strategies/trend_regime_gate/run_trend_regime_gate.py`
Tests: `python3 -m unittest strategies.trend_regime_gate.test_trend_regime_gate`
Paper only. See CALIBRATION.md (pre-registered gate), BACKTEST.md.
