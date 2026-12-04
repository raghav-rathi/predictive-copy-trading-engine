"""Permutation entropy regime filter: registration + re-exports."""

from strategies.entropy_regime import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Permutation Entropy Regime Filter",
        slug="entropy_regime",
        description="Bandt & Pompe (2002) normalized permutation entropy over a rolling 60-bar window of log returns (ordinal patterns m=4, 24 patterns) gating EMA(12)/EMA(26) cross entries: long on a cross up only while PE < 0.75, short on a cross down only while PE < 0.75; exit on the opposite cross or PE rising above 0.85. Flat in high-entropy regimes.",
        source_name="Permutation entropy trend indicator (AlgoEdge Insights)",
        source_url="https://algoedgeinsights.beehiiv.com/p/i-tested-a-physics-indicator-that-claims-to-spot-clean-trends-here-s-what-it-really-measures",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
