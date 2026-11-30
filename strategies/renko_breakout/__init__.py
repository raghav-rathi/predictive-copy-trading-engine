"""Renko brick-range breakout engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.renko_breakout import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Renko Brick-Range Breakout (20-Brick Donchian)",
        slug="renko_breakout",
        description=(
            "Renko bricks of 1.0xATR(14) with the classic "
            "two-box reversal rule; trade 20-brick Donchian "
            "breakouts of the recorded brick extremes -- LONG "
            "when the close crosses above the highest of the "
            "last 20 up-brick tops, SHORT on the mirror below "
            "the lowest of the last 20 down-brick bottoms, "
            "judged against the prior bar's levels. 2xATR "
            "stop, 3xATR trail, 200-bar max hold."
        ),
        source_name="Renko charts -- PatternsWizard; StockSharp Renko docs",
        source_url="https://patternswizard.com/renko-chart/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
