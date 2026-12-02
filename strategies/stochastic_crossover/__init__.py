"""Slow Stochastic crossover: registration + re-exports."""

from strategies.stochastic_crossover import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Slow Stochastic Crossover",
        slug="stochastic_crossover",
        description="George Lane slow stochastic: %K(14) smoothed twice (SMA(3), SMA(3)) to slow %K and %D. Long when slow %K crosses above %D while slow %K < 20; short when it crosses below %D while slow %K > 80; exit on the opposite cross; plus the harness stop/trail.",
        source_name="George Lane Slow Stochastic (StockCharts Stochastic Oscillator)",
        source_url="https://stockcharts.com/school/doku.php?id=chart_school:technical_indicators:stochastic_oscillator",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
