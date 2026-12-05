"""MESA Adaptive Moving Average + FAMA: registration + re-exports."""

from strategies.ehlers_mama import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="MESA Adaptive Moving Average (MAMA/FAMA)",
        slug="ehlers_mama",
        description="MESA Adaptive Moving Average + FAMA (John Ehlers, 2001): Hilbert-transform phase measurement sets the adaptive alpha (fast limit 0.5, slow limit 0.05); MAMA tracks price with a cycle-adaptive rate and FAMA is its slower companion. Long when MAMA crosses above FAMA, short on the cross below; the opposite cross exits (and flips) the position; plus the harness stop/trail.",
        source_name="MESA Adaptive Moving Averages (Ehlers, 2001)",
        source_url="https://docs.wickra.org/Indicators/Indicator-Mama",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
