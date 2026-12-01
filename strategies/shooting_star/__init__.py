"""Shooting star / inverted hammer engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.shooting_star import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Shooting Star / Inverted Hammer (Bulkowski; Nison)",
        slug="shooting_star",
        description=(
            "Shooting star / inverted hammer (Bulkowski, "
            "Encyclopedia of Candlestick Charts; Nison, "
            "Japanese Candlestick Charting Techniques, 1991): "
            "small body in the lower third of the range, "
            "upper shadow >= 2x body, little/no lower shadow. "
            "Shooting star after a rally (close above EMA(50)) "
            "is a short, inverted hammer after a decline "
            "(close below EMA(50)) is a long; both require "
            "next-bar confirmation (close below the star low "
            "or above the hammer high). Exits on a close "
            "beyond the pattern extreme. 2xATR stop, 3xATR "
            "trail, 120-bar max hold."
        ),
        source_name="Thomas Bulkowski, Encyclopedia of Candlestick Charts; Steve Nison, Japanese Candlestick Charting Techniques (1991)",
        source_url="https://thepatternsite.com/ShootingStar.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
