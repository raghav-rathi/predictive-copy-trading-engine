"""Roofing Filter: registration + re-exports."""

from strategies.ehlers_roofing_filter import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Roofing Filter",
        slug="ehlers_roofing_filter",
        description="Roofing Filter (John Ehlers, Cycle Analytics for Traders ch. 7): a two-pole high-pass filter (48-bar cutoff) on the median price removes slow drift and a 10-bar SuperSmoother removes noise, isolating the cyclic component. Long when the filter crosses above zero, short on the cross below; the opposite cross exits (and flips) the position; plus the harness stop/trail.",
        source_name="Roofing Filter (Ehlers, Cycle Analytics for Traders ch. 7)",
        source_url="https://docs.wickra.org/Indicators/Indicator-RoofingFilter",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
