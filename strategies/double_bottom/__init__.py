"""Double Bottom engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.double_bottom import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Double Bottom (Bulkowski W-pattern reversal)",
        slug="double_bottom",
        description=(
            "Bulkowski double bottom (Encyclopedia of Chart "
            "Patterns): two swing lows within 2% separated by "
            ">= 10 bars with a rebound peak >= 1.5xATR between "
            "them; the second bottom must be a rejection "
            "candle. Long on the first hourly close above the "
            "neckline (rebound peak high). Exit on a close "
            "below the second-bottom low or above the "
            "projected target (neckline + pattern height). "
            "4xATR stop (median pattern height), 3xATR trail, "
            "240-bar max hold."
        ),
        source_name="Bulkowski, Encyclopedia of Chart Patterns; Investopedia double-bottom",
        source_url="https://www.investopedia.com/terms/d/doublebottom.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
