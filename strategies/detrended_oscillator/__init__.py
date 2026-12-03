"""Detrended Price Oscillator (DPO): registration + re-exports."""

from strategies.detrended_oscillator import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Detrended Price Oscillator (DPO)",
        slug="detrended_oscillator",
        description="DPO = close - SMA(20) shifted back 11 bars (20/2+1): long when DPO crosses above 0, short when it crosses below 0; exit on the opposite zero cross. The centred average removes the trend so the oscillator measures the pure price cycle; plus the harness stop/trail.",
        source_name="Detrended Price Oscillator (StockCharts / Investopedia)",
        source_url="https://school.stockcharts.com/doku.php?id=technical_indicators:detrended_price_oscillator",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
