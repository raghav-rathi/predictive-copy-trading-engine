"""Williams Fractal breakout: registration + re-exports."""

from strategies.williams_fractal import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Williams Fractal Breakout",
        slug="williams_fractal",
        description="Bill Williams fractal breakout: a fractal is a 5-bar pattern with the middle bar's high above both neighbors' highs (buy fractal) or low below both neighbors' lows (sell fractal); long on close above the most recent up-fractal high, short on close below the most recent down-fractal low; exit on the opposite fractal break. Fractals are recorded at the confirmation bar (center + 2), never at the center bar, so there is no lookahead.",
        source_name="Williams Fractal indicator (Bill Williams; Investopedia)",
        source_url="https://www.investopedia.com/terms/f/fractal.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
