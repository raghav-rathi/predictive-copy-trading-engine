"""Smart Money Concepts (SMC) engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.smc import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Smart Money Concepts (SMC)",
        slug="smc",
        description=(
            "Smart Money Concepts on 1h candles: 5-bar swing pivots "
            "define market structure; BOS continues the trend and "
            "CHoCH reverses it; entries are the first retest of the "
            "order block (last opposing candle before the break) "
            "within 20 bars; exits are the opposing CHoCH. 2xATR "
            "stop, 3xATR trail, 48-bar max hold."
        ),
        source_name="Smart Money Concepts (SMC): How Institutional Price Action Really Works — BY Strategy, MQL5 blog",
        source_url="https://www.mql5.com/en/blogs/post/772237",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
