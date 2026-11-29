"""Ease of Movement (Richard Arms) engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.eom import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Ease of Movement (Richard Arms)",
        slug="eom",
        description=(
            "Richard Arms' Ease of Movement: smoothed (EMA-14) "
            "EOM crosses zero -- LONG on a cross above 0, SHORT "
            "on a cross below 0. EOM = midpoint move scaled by "
            "the price range per unit of volume, so easy moves "
            "on light volume score high. 2xATR stop, 3xATR "
            "trail, 48-bar max hold."
        ),
        source_name="Ease of Movement — Richard Arms",
        source_url="https://www.investopedia.com/terms/e/easeofmovement.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
