"""Upside-Gap Two Crows engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.two_crows import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Upside-Gap Two Crows (Nison bearish reversal)",
        slug="two_crows",
        description=(
            "Steve Nison Upside-Gap Two Crows (Japanese "
            "Candlestick Charting Techniques, 1991, ch. 6): "
            "bearish reversal, short only. In an uptrend "
            "(close above SMA(20)), a white candle with body "
            ">= 0.6xATR, then a black candle opening above the "
            "first candle's close and closing above it, then "
            "a black candle opening inside the second candle's "
            "body and closing below the second candle's close "
            "and at or below the first candle's close. Exit "
            "when the close crosses above SMA(20). 2xATR stop, "
            "3xATR trail, 120-bar max hold."
        ),
        source_name="Steve Nison, Japanese Candlestick Charting Techniques (1991), ch. 6",
        source_url="https://en.wikipedia.org/wiki/Candlestick_pattern",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
