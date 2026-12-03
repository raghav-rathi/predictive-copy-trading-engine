"""Rolling VWAP bands: registration + re-exports."""

from strategies.vwap_bands import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Rolling VWAP Bands",
        slug="vwap_bands",
        description="24h rolling VWAP +/- 1.5 standard deviations of (close - VWAP): long on close crossing above the upper band, short on close crossing below the lower band; exit on close back to the VWAP line. A breakout read of the bands — a close outside the band bets on momentum, not reversion; plus the harness stop/trail.",
        source_name="VWAP (StockCharts / Investopedia)",
        source_url="https://school.stockcharts.com/doku.php?id=technical_indicators:vwap",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
