"""Inverse Fisher Transform of RSI(5): registration + re-exports."""

from strategies.ehlers_fisher_transform import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Inverse Fisher Transform of RSI(5)",
        slug="ehlers_fisher_transform",
        description="Inverse Fisher Transform of RSI(5) (John Ehlers, 2002/2004): Value1 = 0.1*(RSI(5)-50), Value2 = WMA(Value1, 9), IFish = tanh(Value2) in [-1,1]. Always-in flip system: long when IFish crosses above +0.5, short when it crosses below -0.5; the opposite cross exits (and flips) the position; plus the harness stop/trail.",
        source_name="The Inverse Fisher Transform (Ehlers, Stocks & Commodities May 2004)",
        source_url="https://c.mql5.com/forextsd/forum/153/the_inverse_fisher_transform.pdf",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
