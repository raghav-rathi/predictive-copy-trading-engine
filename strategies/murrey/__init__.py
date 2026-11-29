"""Murrey Math octave-grid engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.murrey import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Murrey Math Octave Grid (Gann Eighths)",
        slug="murrey",
        description=(
            "Murrey Math octave grid (T.H. Murrey 1995, Gann "
            "eighths): trailing 64-bar range split into 8ths. "
            "Fade the extremes on rejection -- LONG when the "
            "close crosses back above 0/8 after closing below "
            "it in the last 3 bars, SHORT on the mirror at 8/8. "
            "Exit at the 4/8 magnet. 2xATR stop, 3xATR trail, "
            "48-bar max hold."
        ),
        source_name="Murrey Math — T.H. Murrey (1995), Gann eighths; MQL5 blog",
        source_url="https://www.mql5.com/en/blogs/post/770790",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
