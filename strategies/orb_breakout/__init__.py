"""Toby Crabel opening-range breakout engine: registration + re-exports."""

from strategies.orb_breakout import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Opening Range Breakout (Crabel)",
        slug="orb_breakout",
        description=(
            "Toby Crabel opening range breakout: the UTC-day "
            "opening range is the high/low of the first 4 bars "
            "(00:00-03:00 UTC); within the first 5 bars after "
            "the range completes (04:00-08:00), a close above "
            "or_high with a bar range at least the Stretch "
            "(10-bar mean of min(H-O, O-L)) enters LONG, a "
            "close below or_low with a Stretch-sized bar "
            "enters SHORT. One entry per day per side. Exit "
            "on a close back across the opposite OR level or "
            "when the next day's range completes; 2xATR stop, "
            "3xATR trail, 24-bar max hold."
        ),
        source_name="Crabel NR4 / Opening Range Breakout",
        source_url="https://ideas.finetiqsystems.com/en/ideas/crabel-nr4-orb/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
