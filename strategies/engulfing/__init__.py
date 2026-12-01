"""Engulfing engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.engulfing import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Engulfing (Bulkowski bullish/bearish)",
        slug="engulfing",
        description=(
            "Thomas Bulkowski engulfing (Encyclopedia of "
            "Candlestick Charts; StockCharts candlestick "
            "dictionary): two-sided. Bullish -- a red candle "
            "fully engulfed by the next green candle (open "
            "<= red close, close >= red open, larger body) "
            "after a downtrend (close below EMA(50)), with "
            "engulfing-bar volume > 1.2x the 20-bar average; "
            "bearish is the mirror after an uptrend. The "
            "opposite engulfing pattern exits the trade. "
            "2xATR stop, 3xATR trail, 120-bar max hold."
        ),
        source_name="Thomas Bulkowski, Encyclopedia of Candlestick Charts; StockCharts candlestick dictionary",
        source_url="https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_engulfing_pattern",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
