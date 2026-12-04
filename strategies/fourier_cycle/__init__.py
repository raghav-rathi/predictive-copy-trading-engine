"""Rolling FFT Dominant Cycle: registration + re-exports."""

from strategies.fourier_cycle import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Rolling FFT Dominant Cycle",
        slug="fourier_cycle",
        description="Rolling 128-bar FFT on detrended log closes (Ehlers cycle lineage): long when the dominant cycle (period 8-64 bars) is in its rising phase quadrant with advancing phase, spectral concentration > 0.25, and price above EMA(50); short on the mirror; exit when the phase turns or concentration falls below 0.15. Entries fire once per phase turn; plus the harness stop/trail.",
        source_name="Fourier Analysis of Market Cycles (Quantopia)",
        source_url="https://www.quantopia.net/time-series/fourier-analysis-market-cycles/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
