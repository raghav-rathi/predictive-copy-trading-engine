"""CCI +/-100 breakout (thrust): registration + re-exports."""

from strategies.cci_system import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="CCI +/-100 Breakout (Thrust)",
        slug="cci_system",
        description="Donald Lambert CCI(20) breakout: long when CCI crosses above +100 (momentum thrust up), short when it crosses below -100; exit when CCI falls back inside the level (+100 for longs, -100 for shorts). Edge-based entries — a CCI that stays beyond the level enters only on the crossing bar — plus the harness stop/trail.",
        source_name="Donald Lambert CCI ±100 breakout (StockCharts Commodity Channel Index)",
        source_url="https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/commodity-channel-index-cci",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
