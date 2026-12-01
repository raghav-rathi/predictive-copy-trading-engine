"""Volatility Contraction Pattern engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.volatility_contraction import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Volatility Contraction Pattern (Minervini VCP)",
        slug="volatility_contraction",
        description=(
            "Mark Minervini Volatility Contraction Pattern "
            "(Trade Like a Stock Market Wizard, 2013): a base "
            "of 2-3 successive pullbacks off a rising 50 EMA, "
            "each pullback shallower than the prior "
            "(pullback2 < 0.8x pullback1, ATR shrinking too). "
            "Long on a breakout close above the base high "
            "(last swing high) with volume > 1.3x its 20-bar "
            "average. Stop below the base low / last "
            "contraction low (signal exit), target 2x risk "
            "(4xATR). Long-only trend-continuation."
        ),
        source_name="Mark Minervini, Trade Like a Stock Market Wizard (2013)",
        source_url="https://patternswizard.com/volatility-contraction-pattern/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
