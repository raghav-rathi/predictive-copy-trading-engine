"""Vortex Indicator with rising-line confirmation: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.vortex_indicator import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Vortex Indicator (Confirmed Cross)",
        slug="vortex_indicator",
        description="Vortex Indicator(14) with rising-line confirmation: long when VI+ crosses above VI- AND VI+ is rising vs the prior bar; short on the mirror. Exits on the plain opposite cross. The confirmation filters out crosses caused by the opposing line falling rather than the new leader strengthening; plus the harness stop/trail.",
        source_name="Vortex Indicator (Botes & Siepman, TASC Jan 2010)",
        source_url="https://www.investopedia.com/terms/v/vortex-indicator-vi.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
