"""EMA crossover with trend filter: registration + re-exports."""

from strategies.ema_crossover import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="EMA Crossover with Trend Filter",
        slug="ema_crossover",
        description="EMA(9)/EMA(21) crossover with an EMA(50) trend filter: long when EMA(9) crosses above EMA(21) while the close is above EMA(50), short on the mirror; exits are the opposite fast/slow cross with no filter. The trend filter vetoes counter-trend crosses that the plain ema_cross system trades; plus the harness stop/trail.",
        source_name="EMA crossover with trend filter (John J. Murphy, Technical Analysis of the Financial Markets)",
        source_url="https://www.primerankacademy.site/indicatorsgyan/indicator-cheatsheet",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
