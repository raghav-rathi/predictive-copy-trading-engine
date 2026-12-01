"""Evening Star engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.evening_star import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Evening Star (Bulkowski bearish reversal)",
        slug="evening_star",
        description=(
            "Bulkowski Evening Star (thepatternsite.com; "
            "StockCharts candlestick dictionary): bearish "
            "3-candle reversal, short only. In an uptrend "
            "(close above EMA(50)), a long green candle with "
            "body >= 0.5xATR, then a small-bodied star "
            "opening above the first candle's close, then a "
            "long red candle closing at least past the "
            "first candle's body midpoint. Exit when the "
            "close crosses above the star's high. 2xATR stop, "
            "3xATR trail, 120-bar max hold."
        ),
        source_name="Bulkowski, thepatternsite.com; StockCharts candlestick dictionary",
        source_url="https://thepatternsite.com/eveningstar.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
