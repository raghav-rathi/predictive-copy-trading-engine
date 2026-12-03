"""Relative Vigor Index (RVI): registration + re-exports."""

from strategies.relative_vigor import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Relative Vigor Index",
        slug="relative_vigor",
        description="Relative Vigor Index (John Ehlers): RVI = (close - open) smoothed vs (high - low) smoothed over 10 bars, signal line = 4-bar weighted average of RVI; long on RVI crossing above signal while RVI < 0, short on cross below while RVI > 0; exit on the opposite cross.",
        source_name="Relative Vigor Index (StockCharts / John Ehlers)",
        source_url="https://school.stockcharts.com/doku.php?id=technical_indicators:relative_vigor_index",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
