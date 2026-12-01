"""Volume Spike engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.volume_spike import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Volume Spike (Bulkowski / Williams climax reversal)",
        slug="volume_spike",
        description=(
            "Volume climax reversal (Bulkowski volume climax; "
            "Tom Williams VSA climax bar): volume >= 2.5x its "
            "20-bar average AND bar range >= 1.5x the 20-bar "
            "median range marks a climax bar. Fade it: long a "
            "down bar closing in the upper half of its range "
            "(selling climax), short an up bar closing in the "
            "lower half (buying climax), both confirmed by the "
            "next bar closing beyond the climax midpoint. "
            "Two-sided mean-reversion. Exit on a close beyond "
            "the climax extreme or on an opposite confirmed "
            "climax. 2xATR stop, 3xATR trail, 120-bar max hold."
        ),
        source_name="Thomas N. Bulkowski, Encyclopedia of Chart Patterns / 7 Chart Patterns (volume climax); Tom Williams, Master the Markets (VSA climax)",
        source_url="https://thepatternsite.com/VolumeStudy.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
