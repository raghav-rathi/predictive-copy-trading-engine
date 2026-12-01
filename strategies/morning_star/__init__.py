"""Morning Star engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.morning_star import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Morning Star (Bulkowski bullish reversal)",
        slug="morning_star",
        description=(
            "Bulkowski Morning Star (thepatternsite.com; "
            "StockCharts candlestick dictionary): bullish "
            "3-candle reversal, long only. In a downtrend "
            "(close below EMA(50)), a long red candle with "
            "body >= 0.5xATR, then a small-bodied star "
            "opening below the first candle's close, then a "
            "long green candle closing at least past the "
            "first candle's body midpoint. Exit when the "
            "close crosses below the star's low. 2xATR stop, "
            "3xATR trail, 120-bar max hold."
        ),
        source_name="Bulkowski, thepatternsite.com; StockCharts candlestick dictionary",
        source_url="https://thepatternsite.com/morningstar.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
