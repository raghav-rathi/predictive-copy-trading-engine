"""Cross-sectional momentum engine: registration + re-exports.

MULTI-COIN CONTRACT: unlike single-coin strategies, the SPEC
for this slug takes a dict of coin -> DataFrame. ``add_indicators``
is ``indicators.add_indicators_multi`` and ``add_signals`` is
``signals.add_signals_multi``; both take/return a dict of
frames keyed by coin (BTC, ETH, HYPE). The pinned-window
single-coin driver cannot run this slug -- its own
run_backtest.py is the source of truth.
"""

from strategies.base import StrategySpec
from strategies.cross_sectional_momentum import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Cross-Sectional Momentum Rotation (Jegadeesh & Titman 1993)",
        slug="cross_sectional_momentum",
        description=(
            "Jegadeesh & Titman (1993) cross-sectional momentum "
            "on BTC/ETH/HYPE: trailing 72-bar return skipping "
            "the most recent 24 bars, ranked across the 3 coins "
            "each bar. LONG the rank-1 coin when its momentum "
            "is positive, SHORT the rank-3 coin when its "
            "momentum is negative; exit when the rank is lost. "
            "2xATR stop, 3xATR trail, 168-bar max hold."
        ),
        source_name="Jegadeesh & Titman, Returns to Buying Winners and Selling Losers, J. Finance 48(1), 65-91 (1993)",
        source_url="https://doi.org/10.1111/j.1540-6261.1993.tb04702.x",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators_multi,
        add_signals=signals.add_signals_multi,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
