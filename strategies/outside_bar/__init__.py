"""Outside Bar engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.outside_bar import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Outside Bar (mother-bar breakout)",
        slug="outside_bar",
        description=(
            "Al Brooks / Larry Williams outside bar: a bar "
            "that fully engulfs the prior bar's range with "
            "range >= 1.3x the 20-bar median range is the "
            "mother bar. Long on a close above the mother "
            "high (only above EMA(50)), short on a close "
            "below the mother low (only below EMA(50)). Exit "
            "on a close back through the opposite side of "
            "the mother bar (failed breakout). 2xATR stop, "
            "3xATR trail, 120-bar max hold."
        ),
        source_name="Al Brooks, Reading Price Charts Bar by Bar; Larry Williams outside-bar concept",
        source_url="https://www.investopedia.com/terms/o/outsidebar.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
