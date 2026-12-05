"""True Strength Index: registration + re-exports."""

from strategies.tsi_true_strength import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="True Strength Index",
        slug="tsi_true_strength",
        description="True Strength Index (William Blau, 1991): TSI = 100 * EMA(EMA(m,25),13) / EMA(EMA(|m|,25),13) where m is the close-to-close change, with an EMA(7) signal line. Long when TSI crosses above its signal while TSI > 0, short when it crosses below while TSI < 0; exit on the opposite cross or a zero-line cross; plus the harness stop/trail.",
        source_name="True Strength Index (Wikipedia)",
        source_url="https://en.wikipedia.org/wiki/True_strength_index",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
