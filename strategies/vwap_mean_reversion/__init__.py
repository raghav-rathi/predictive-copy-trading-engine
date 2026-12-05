"""Session VWAP mean reversion: registration + re-exports."""

from strategies.vwap_mean_reversion import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Session VWAP Mean Reversion",
        slug="vwap_mean_reversion",
        description="Session VWAP (UTC-day anchor) +/- 2 sigma mean reversion with a Wilder ADX(14) regime filter: long below the lower band when ADX < 22, short above the upper band when ADX < 22, edge-based entries; exit on a return to VWAP or ADX > 25; plus the harness stop/trail.",
        source_name="Mean Reversion Trading Against VWAP Bands in Ranging Regimes (Prop Ledger)",
        source_url="https://prop-ledger.org/learn/paper/strategy-mean-reversion-trading-against-vwap-bands-in-ranging-regimes",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
