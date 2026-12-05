"""Supertrend (ATR): registration + re-exports."""

from strategies.supertrend_atr import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Supertrend (ATR)",
        slug="supertrend_atr",
        description="Supertrend (Olivier Seban): ATR(10) with multiplier 3.0 on HL2; final bands ratchet with the trend state (lower band only rises in an up-state, upper band only falls in a down-state); the state flips when the close crosses the active band. Long on a flip to up-state, short on a flip to down-state; exit on the opposite flip; plus the harness stop/trail.",
        source_name="Supertrend (LuxAlgo)",
        source_url="https://www.luxalgo.com/library/concept/supertrend/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
