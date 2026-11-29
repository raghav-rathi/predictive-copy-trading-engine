"""ADXR engine: registration + re-exports."""

from strategies.adxr import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="ADXR — Wilder Average Directional Movement Rating",
        slug="adxr",
        description=(
            "Wilder ADXR trend system: enter on a +DI/-DI cross "
            "only while ADXR -- the average of ADX now and ADX "
            "14 bars ago -- is rising, so a cross in a stalling "
            "trend is skipped. Exit on the opposite DI cross. "
            "2xATR stop, 3xATR trail, 48-bar max hold."
        ),
        source_name="ADXR — J. Welles Wilder, New Concepts in Technical Trading Systems (1978)",
        source_url="https://www.investopedia.com/terms/a/adx.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
