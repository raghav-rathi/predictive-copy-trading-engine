"""Piercing line engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.piercing_line import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Bullish Piercing Line (Nison)",
        slug="piercing_line",
        description=(
            "Steve Nison bullish piercing line (Japanese "
            "Candlestick Charting Techniques, 1991): "
            "long-only. A long red body (body >= 0.5x "
            "range, range >= 0.5x ATR(14)) followed by a "
            "bar that opens below the prior low and closes "
            "above the midpoint of the prior body and above "
            "its own open. Entry at the next bar's open. "
            "1.5xATR stop, 24-bar max hold, no target, no "
            "trail."
        ),
        source_name="Steve Nison, Japanese Candlestick Charting Techniques (1991); Thomas Bulkowski, Encyclopedia of Candlestick Charts",
        source_url="https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_piercing_line",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
