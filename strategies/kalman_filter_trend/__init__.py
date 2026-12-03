"""Kalman filter trend following: registration + re-exports."""

from strategies.kalman_filter_trend import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Kalman Filter Trend Following",
        slug="kalman_filter_trend",
        description="1-D Kalman filter on closes (random-walk state, Q=0.01, R=1.0 fixed a priori; steady-state gain ~0.09); long when filtered price crosses above its own 20-bar SMA and price is above the filter, short on the mirror; exit when price crosses back through the filtered line.",
        source_name="Kalman filter based trading strategy (QuantStart)",
        source_url="https://www.quantstart.com/articles/Kalman-Filter-Based-Trading-Strategy/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
