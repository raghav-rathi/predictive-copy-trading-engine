"""Arnaud Legoux Moving Average trend: registration + re-exports."""

from strategies.alma_trend import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Arnaud Legoux Moving Average Trend",
        slug="alma_trend",
        description="Arnaud Legoux Moving Average ALMA(9, offset 0.85, sigma 6) (Legoux & Kouzis-Loukas 2009): long when close is above a rising ALMA, short when close is below a falling ALMA, edge-based entries on the first bar both conditions hold; exit when the ALMA stops moving in the trade's direction; plus the harness stop/trail.",
        source_name="Arnaud Legoux Moving Average (TA-Lib)",
        source_url="https://ta-lib.org/functions/alma.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
