"""Separating lines engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.separating_lines import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Separating Lines (Nison ch. 7, p. 147)",
        slug="separating_lines",
        description=(
            "Steve Nison separating lines (Japanese "
            "Candlestick Charting Techniques, 1991, ch. 7, "
            "p. 147): a 2-candle continuation pattern -- a "
            "black candle followed by a white candle opening "
            "at (practically) the same open and closing above "
            "it, in an uptrend (close above SMA(20)); the "
            "bearish mirror in a downtrend. The same-open "
            "rule uses a 0.1xATR tolerance, since exact "
            "repeat opens never happen on 1h crypto. Exit on "
            "an SMA(20) cross. 2xATR stop, 3xATR trail, "
            "120-bar max hold."
        ),
        source_name="Separating lines (Steve Nison, Japanese Candlestick Charting Techniques, ch. 7, p. 147)",
        source_url="https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
