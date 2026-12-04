"""Williams Accumulation/Distribution: registration + re-exports."""

from strategies.williams_accumulation_distribution import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Williams Accumulation/Distribution",
        slug="williams_accumulation_distribution",
        description="Larry Williams WAD (TA-Lib wad): cumulative price-only accumulation — if close > prev close add (close - min(prev close, low)); if close < prev close add (close - max(prev close, high)); else 0. Signal is the oscillator WAD - SMA(WAD, 13): long on a cross above 0 with close above EMA(20), short on a cross below 0 with close below EMA(20); exit on the opposite cross. WAD uses no volume.",
        source_name="Williams Accumulation/Distribution (TA-Lib wad)",
        source_url="https://ta-lib.org/functions/wad.html",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
