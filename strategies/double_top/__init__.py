"""Double top engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.double_top import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Double Top (M-pattern) short (Bulkowski; Investopedia)",
        slug="double_top",
        description=(
            "Double top (Bulkowski, Encyclopedia of Chart "
            "Patterns; Investopedia): two 10-bar fractal "
            "swing highs within 2% of each other, >= 10 bars "
            "apart, with a pullback trough >= 1.5xATR deep; "
            "the second top must be a rejection candle. Short "
            "on an hourly close below the neckline (trough "
            "low) after the second top confirms. Stop above "
            "the second top (signal exit), target = pattern "
            "height projected down. 2xATR stop, 3xATR trail, "
            "120-bar max hold."
        ),
        source_name="Thomas Bulkowski, Encyclopedia of Chart Patterns; Investopedia, Double Top",
        source_url="https://www.investopedia.com/terms/d/doubletop.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
