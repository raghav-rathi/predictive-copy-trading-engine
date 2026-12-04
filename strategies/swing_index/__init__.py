"""Wilder Swing Index + ASI: registration + re-exports."""

from strategies.swing_index import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Wilder Swing Index (ASI Breakout)",
        slug="swing_index",
        description="Wilder Swing Index / Accumulative Swing Index (1978): long when ASI breaks above its prior 20-bar swing high with close above EMA(20), short on the mirror break below the prior 20-bar swing low with close below EMA(20); exit on ASI breaking the opposite 20-bar swing extreme. Crypto has no exchange limit move, so T = 3 x ATR(14), rolling per coin. Edge-based entries.",
        source_name="Swing Index (FinanceToolkit / Wilder)",
        source_url="https://www.jeroenbouma.com/projects/financetoolkit/docs/technicals/swing-index",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
