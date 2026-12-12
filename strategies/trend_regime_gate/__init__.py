"""Trend regime gate (batch 63): EMA(200)-aligned gating of the
registry winners (day_of_week_effect + hammer). Gate pre-registered
in CALIBRATION.md; reported two-sided if anti-aligned entries win.
Paper only."""

from strategies.trend_regime_gate import regime

__all__ = ["regime"]
