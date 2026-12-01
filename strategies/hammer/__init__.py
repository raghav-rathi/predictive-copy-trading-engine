"""Hammer / hanging man engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.hammer import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Hammer / Hanging Man (Nison)",
        slug="hammer",
        description=(
            "Steve Nison hammer / hanging man (Japanese "
            "Candlestick Charting Techniques, 1991): "
            "two-sided. Small body in the upper third of "
            "the range, long lower shadow >= 2x body, "
            "little/no upper shadow. A hammer after a "
            "decline (close below EMA(50)) is long, a "
            "hanging man after a rally (close above "
            "EMA(50)) is short, each only on next-bar "
            "confirmation (close above the hammer high / "
            "below the hanging-man low). The confirmed "
            "opposite shape exits the trade. 2xATR stop, "
            "3xATR trail, 120-bar max hold."
        ),
        source_name="Steve Nison, Japanese Candlestick Charting Techniques (1991); Thomas Bulkowski, Encyclopedia of Candlestick Charts",
        source_url="https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_hammer",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
