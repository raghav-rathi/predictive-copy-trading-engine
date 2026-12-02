"""Williams %R: registration + re-exports."""

from strategies.williams_r import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Williams %R",
        slug="williams_r",
        description="Larry Williams %R(14): long when %R crosses above -80 (turning out of oversold), short when it crosses below -20 (turning out of overbought); exit a long when %R reaches -20, a short when it reaches -80; plus the harness stop/trail.",
        source_name="Williams %R (Larry Williams, 1973)",
        source_url="https://blog.ueex.com/williams-r-indicator/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
