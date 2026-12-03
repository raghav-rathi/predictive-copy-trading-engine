"""Price Channel breakout: registration + re-exports."""

from strategies.price_channel import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Price Channel Breakout",
        slug="price_channel",
        description="20-bar Donchian price channel (prior 20 bars): long on close above the 20-bar high, short on close below the 20-bar low; exit on close back through the channel midpoint. The midpoint exit banks a breakout early instead of waiting for a full round trip to the opposite edge; plus the harness stop/trail.",
        source_name="Price Channels (StockCharts, Donchian channel lineage)",
        source_url="https://school.stockcharts.com/doku.php?id=technical_indicators:price_channels",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
