"""Breakaway pattern engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.breakaway_pattern import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Breakaway Pattern (Nison ch. 8)",
        slug="breakaway_pattern",
        description=(
            "Steve Nison breakaway (Japanese Candlestick "
            "Charting Techniques, 1991, ch. 8): a 5-candle "
            "reversal -- four long-bodied candles grinding "
            "one way with two small slowing candles, then a "
            "strong opposite candle closing back into the "
            "gap zone. LONG the bullish version after a "
            "decline (close below SMA(20)), SHORT the "
            "bearish mirror after a rise. Exit on an SMA(20) "
            "cross. 2xATR stop, 3xATR trail, 120-bar max hold."
        ),
        source_name="Breakaway pattern (Steve Nison, Japanese Candlestick Charting Techniques, ch. 8)",
        source_url="https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
