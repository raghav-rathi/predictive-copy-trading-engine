"""Volume Price Trend (VPT) engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.vpt import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Volume Price Trend (Granville)",
        slug="vpt",
        description=(
            "Joseph Granville's Volume Price Trend: cumulative "
            "volume-weighted price change, traded on crosses "
            "of its EMA(9) signal line -- long on VPT crossing "
            "above the signal, short on crossing below, exits "
            "on the opposite cross. 2xATR stop, 3xATR trail, "
            "48-bar max hold."
        ),
        source_name="Volume Price Trend — Joseph Granville",
        source_url="https://www.investopedia.com/terms/v/volumepricetrend.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
