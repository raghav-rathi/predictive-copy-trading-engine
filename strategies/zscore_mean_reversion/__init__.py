"""Z-score mean reversion: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.zscore_mean_reversion import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Z-Score Mean Reversion",
        slug="zscore_mean_reversion",
        description="Plain price-vs-SMA(20) z-score mean reversion: long when z < -2.0, short when z > +2.0, exit when z returns to 0. Level-based entries and exits, no Bollinger-band framing and no extra filter; plus the harness stop/trail.",
        source_name="Z-score mean reversion (statistical, ±2σ)",
        source_url="https://quantstock.org/strategy-guide/zscore",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
