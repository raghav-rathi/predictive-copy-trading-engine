"""VWAP reclaim engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.vwap_reclaim import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="VWAP Reclaim (daily-anchored)",
        slug="vwap_reclaim",
        description=(
            "Daily-anchored VWAP reclaim (standard VWAP "
            "prop-trading concept; VWAP as the institutional "
            "fair-value benchmark). Long when price has been "
            "below VWAP for >= 6 bars and closes back above "
            "VWAP while VWAP is flat-to-rising over the last "
            "12 bars; short symmetrically. Exit on the "
            "opposite reclaim. 2xATR stop, 3xATR trail, "
            "3xATR target, 120-bar max hold, two-sided."
        ),
        source_name="VWAP (Investopedia); volume-weighted average price (Wikipedia)",
        source_url="https://www.investopedia.com/terms/v/vwap.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
