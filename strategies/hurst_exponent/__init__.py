"""Hurst exponent regime filter: registration + re-exports."""

from strategies.hurst_exponent import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Hurst Exponent Regime Filter",
        slug="hurst_exponent",
        description="Rolling 100-bar Hurst exponent (rescaled-range) regime filter: trend regime when H > 0.55, mean-reversion regime when H < 0.45; in trend regime trade EMA(12)/EMA(26) cross in the direction of the cross, in mean-reversion regime fade the cross; flat/no entries in the 0.45-0.55 dead zone; exit on the opposite EMA cross.",
        source_name="Hurst exponent / rescaled range analysis (Investopedia)",
        source_url="https://www.investopedia.com/terms/h/hurstexponent.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
