"""NR4 volatility-expansion engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.nr4 import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="NR4 Bracket Breakout",
        slug="nr4",
        description=(
            "Toby Crabel NR4: a bar whose range is strictly "
            "narrower than each of the previous 3 bars arms a "
            "high/low bracket; a close above the NR4 high "
            "(long) or below the NR4 low (short) on the "
            "immediately next bar enters the volatility "
            "expansion, otherwise the setup expires. Exit on "
            "the opposite entry; 2xATR stop, 3xATR trail, "
            "24-bar max hold."
        ),
        source_name="Crabel NR4 — Finetiq Systems",
        source_url="https://ideas.finetiqsystems.com/en/ideas/crabel-nr4-orb/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
