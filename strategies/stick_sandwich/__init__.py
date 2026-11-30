"""Stick Sandwich engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.stick_sandwich import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Stick Sandwich (Nison bullish reversal)",
        slug="stick_sandwich",
        description=(
            "Steve Nison Stick Sandwich (Japanese Candlestick "
            "Charting Techniques, 1991): bullish reversal, "
            "long only. In a decline (close below SMA(20)), a "
            "black candle with body >= 0.5xATR, then a white "
            "candle closing above the first candle's body "
            "midpoint, then a black candle closing within "
            "0.1xATR of the first candle's close (matching "
            "closes). Exit when the close crosses below the "
            "matched-close support. 2xATR stop, 3xATR trail, "
            "120-bar max hold."
        ),
        source_name="Steve Nison, Japanese Candlestick Charting Techniques (1991); pattern detail",
        source_url="https://therighttrader.com/learn/candlestick-patterns/stick-sandwich",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
