"""Keltner Channel breakout: registration + re-exports."""

from strategies.keltner_channel import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Keltner Channel Breakout",
        slug="keltner_channel",
        description="Keltner Channel breakout (Chester Keltner, popularized by Linda Raschke): EMA(20) centerline with bands at +/- 2x ATR(10); long on close above the upper band, short below the lower band; exit on close back inside the channel. Plus the harness stop/trail.",
        source_name="Keltner Channel (Chester Keltner; Linda Raschke)",
        source_url="https://www.investopedia.com/terms/k/keltnerchannel.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
