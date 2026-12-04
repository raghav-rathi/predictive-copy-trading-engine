"""ARIMA(5,1,0) forecast direction: registration + re-exports."""

from strategies.arima_forecast import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="ARIMA(5,1,0) Forecast Direction",
        slug="arima_forecast",
        description="Box-Jenkins ARIMA(5,1,0): numpy-OLS AR(5) on log returns, rolling 500-bar window refit every 24 bars, 1-step-ahead forecast; long when the forecast exceeds +0.0005 with close above EMA(50), short on the mirror; exit when the forecast changes sign or price crosses to the opposite EMA(50) side. Honest caveat: ARIMA forecasts mostly track the last value, so the forecast is a weak directional filter gated by the EMA confirmation.",
        source_name="ARIMA time-series forecasting (tildalice / Prandev)",
        source_url="https://tildalice.io/time-series-stock-forecasting/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
