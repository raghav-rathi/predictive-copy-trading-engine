"""Three Black Crows engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.three_black_crows import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Three Black Crows (short only)",
        slug="three_black_crows",
        description=(
            "Classic Three Black Crows candlestick pattern "
            "(Nison): three consecutive long-bodied down "
            "candles, closes strictly descending, each of "
            "the 2nd and 3rd opening within the prior "
            "candle's body. SHORT on the 3rd crow's close; "
            "exit on the first bullish close. 2xATR stop, "
            "3xATR trail, 24-bar max hold. Shorts only."
        ),
        source_name="Three Black Crows — classic candlestick pattern (Nison)",
        source_url="https://www.investopedia.com/terms/t/three-black-crows.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
