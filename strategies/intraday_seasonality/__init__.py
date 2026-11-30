"""Intraday seasonality engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.intraday_seasonality import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Intraday Seasonality (Walk-Forward Hour-of-Day)",
        slug="intraday_seasonality",
        description=(
            "Walk-forward hour-of-day seasonality: trailing "
            "30-day mean log-return per UTC hour, ranked each "
            "bar; LONG the runs of top-6 hours and SHORT the "
            "runs of bottom-6 hours, entering on the bar "
            "before the target hour so execution lands at "
            "that hour's open. Hours are learned from "
            "trailing data, never hard-coded. 2xATR stop, "
            "3xATR trail, 24-bar max hold."
        ),
        source_name="QuantPedia -- The Seasonality of Bitcoin; Hansen et al. 2021",
        source_url="https://quantpedia.com/the-seasonality-of-bitcoin/?a=6080",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
