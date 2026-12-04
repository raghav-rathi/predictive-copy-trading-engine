"""Delta-neutral funding farm: registration + re-exports."""

from strategies.delta_neutral_funding_farm import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Delta-Neutral Funding Farm",
        slug="delta_neutral_funding_farm",
        description="Market-neutral funding harvest (NOT directional): hold one coin at a time as short perp + long spot on the coin with the highest 7-day average funding rate; switch only when the candidate beats the held coin by more than the 4-leg switch cost over a 720h horizon (2.68 APY points); close to flat if the held coin's 7d average funding turns negative. Funding accrues hourly at +rate for the short perp (rate > 0 means longs pay shorts).",
        source_name="Delta-neutral funding farm (STRATEGY_RESEARCH.md §3; djienne/delta_neutral_hyperliquid_perp_spot)",
        source_url="https://github.com/djienne/delta_neutral_hyperliquid_perp_spot",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
