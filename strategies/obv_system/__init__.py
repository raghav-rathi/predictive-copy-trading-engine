"""On-Balance Volume trend system: registration + re-exports."""

from strategies.obv_system import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="On-Balance Volume Trend System",
        slug="obv_system",
        description="On-Balance Volume trend system (Joseph Granville): OBV rising + price above SMA(20) = long; OBV falling + price below SMA(20) = short; exit when the OBV direction flips. Plus the harness stop/trail.",
        source_name="On-Balance Volume (Joseph Granville)",
        source_url="https://school.stockcharts.com/doku.php?id=technical_indicators:on_balance_volume_obv",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
