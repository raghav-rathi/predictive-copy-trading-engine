"""Triple Exponential Moving Average (TEMA): registration + re-exports."""

from strategies.triple_ema import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Triple Exponential Moving Average (TEMA)",
        slug="triple_ema",
        description="Triple Exponential Moving Average (Patrick Mulloy): TEMA(21) vs TEMA(50) cross with a TEMA(100) trend filter; long on cross up above TEMA(100), short on the mirror; exits are the opposite TEMA cross. Plus the harness stop/trail.",
        source_name="Triple Exponential Moving Average (Patrick Mulloy)",
        source_url="https://www.investopedia.com/terms/t/triple-exponential-moving-average.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
