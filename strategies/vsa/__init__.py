"""Volume Spread Analysis (VSA): registration + re-exports."""

from strategies.vsa import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Volume Spread Analysis",
        slug="vsa",
        description="Volume Spread Analysis (VSA, Tom Williams / Wyckoff): no-demand (up bar, narrow spread, volume below each of the prior 2 bars) and upthrust (new high, close below midpoint, high volume) are bearish; no-supply (mirror of no-demand) and stopping volume (down bar, wide spread, ~2x average volume, close mid-to-high) are bullish. Entries fire only on the next bar's confirmation (close in the setup's direction); exits on the opposite confirmed setup; plus the harness stop/trail.",
        source_name="Volume Spread Analysis (ChartLabs guide; LuxAlgo no-demand/no-supply bars)",
        source_url="https://chartlabs.io/guides/volume-spread-analysis",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
