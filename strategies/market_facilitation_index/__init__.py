"""Bill Williams Market Facilitation Index: registration + re-exports."""

from strategies.market_facilitation_index import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Bill Williams Market Facilitation Index",
        slug="market_facilitation_index",
        description="Bill Williams Market Facilitation Index (Trading Chaos): MFI = (H-L)/V classified Green/Fade/Fake/Squat against the prior bar; long when the bar after a Squat closes above the squat bar's high with volume up, short on the mirror; exit on a Fade bar or a failed breakout past the squat bar's other extreme; plus the harness stop/trail.",
        source_name="Bill Williams Market Facilitation Index (LuxAlgo)",
        source_url="https://www.luxalgo.com/library/concept/bill-williams-market-facilitation-index/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
