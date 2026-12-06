"""Cascade stand-aside overlay: registration + re-exports.

The registered spec is the overlay on day_of_week_effect (the
default ``underlying`` of signals.add_signals). run_backtest.py
tests the overlay on BOTH registry winners, each with its own
RiskConfig (see risk.py).
"""

from strategies.base import StrategySpec
from strategies.cascade_standaside import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Cascade Stand-Aside Overlay",
        slug="cascade_standaside",
        description=(
            "Liquidation-cascade stand-aside overlay (ledger research "
            "review finding #6, 2026-12-06): a cascade bar is range "
            "> 3x ATR(14) AND volume > 2x trailing-20-bar median AND "
            "|close-open| > 1.5x ATR(14). New entries are suppressed "
            "for the next 6 bars after a cascade bar, both directions; "
            "existing positions keep their normal exits. Cascades are "
            "a filter, never a signal. Applied here to "
            "day_of_week_effect; run_backtest.py also applies it to "
            "hammer, each under its own RiskConfig."
        ),
        source_name="Repo ledger research review 2026-12-06 finding #6; QuantumFlow Hyperliquid whale tracking",
        source_url="https://quantumflow.tech/learn/hyperliquid-whale-tracking/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
