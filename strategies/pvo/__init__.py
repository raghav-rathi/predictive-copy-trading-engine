"""Percentage Volume Oscillator engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.pvo import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Percentage Volume Oscillator (PVO)",
        slug="pvo",
        description=(
            "Classic Percentage Volume Oscillator: PVO = "
            "(EMA12(volume) - EMA26(volume)) / EMA26(volume) * 100. "
            "Long on PVO crossing above 0, short on PVO crossing "
            "below 0; exit when PVO crosses its 9-period signal "
            "line. 2xATR stop, 3xATR trail, 48-bar max hold."
        ),
        source_name="Percentage Volume Oscillator (classic volume oscillator)",
        source_url="https://www.investopedia.com/terms/p/percentage-volume-oscillator-pvo.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
