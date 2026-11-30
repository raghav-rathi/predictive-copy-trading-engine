"""Three River Bottom engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.three_river_bottom import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Three River Bottom (long only)",
        slug="three_river_bottom",
        description=(
            "Steve Nison Three River Bottom (Japanese "
            "Candlestick Charting Techniques, 1991, ch. 6): "
            "a long black candle with a long lower shadow, "
            "followed by a hammer probing below its low, "
            "followed by a white candle closing above the "
            "hammer's close -- all in a decline (close below "
            "SMA(20)). LONG on the 3rd river's close; exit "
            "when the close crosses back below SMA(20). "
            "2xATR stop, 3xATR trail, 120-bar max hold. "
            "Longs only."
        ),
        source_name="Three River Bottom — Steve Nison, Japanese Candlestick Charting Techniques (1991), ch. 6",
        # No URL was supplied for this source (book chapter);
        # the citation above is the source, no link guessed.
        source_url="https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
