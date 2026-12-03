"""Moving Average Ribbon: registration + re-exports."""

from strategies.ma_ribbon import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Moving Average Ribbon",
        slug="ma_ribbon",
        description="8-EMA ribbon (10, 15, 20, 25, 30, 35, 40, 45): long when the ribbon is fully ordered ascending with price above the fastest EMA, short on the mirror fully-descending order; exit when the ribbon order breaks (fastest crosses the second-fastest). Entries fire once per ordered regime; plus the harness stop/trail.",
        source_name="Moving Average Ribbon (Investopedia)",
        source_url="https://www.investopedia.com/terms/m/moving-average-ribbon.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
