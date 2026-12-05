"""Hull Moving Average trend: registration + re-exports."""

from strategies.hma_trend import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Hull Moving Average Trend",
        slug="hma_trend",
        description="Hull Moving Average HMA(16) (Alan Hull 2005): long when close is above a rising HMA, short when close is below a falling HMA, edge-based entries on the first bar both conditions hold; exit when the HMA stops moving in the trade's direction; plus the harness stop/trail.",
        source_name="Hull Moving Average (TA-Lib)",
        source_url="https://ta-lib.org/functions/hma.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
