"""Price Momentum Oscillator: registration + re-exports."""

from strategies.pmo_price_momentum import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Price Momentum Oscillator",
        slug="pmo_price_momentum",
        description="Price Momentum Oscillator (Carl Swenlin, DecisionPoint): roc = 100*(close/close[1]-1), double-smoothed with Swenlin's custom EMA (smoothing constant 2/period): PMO = customEMA(10*customEMA(roc,35),20), signal = standard EMA(PMO,10). Long when PMO crosses above its signal, short on a cross below; exit on the opposite cross; plus the harness stop/trail.",
        source_name="Price Momentum Oscillator (Wickra/DecisionPoint)",
        source_url="https://docs.wickra.org/Indicators/Indicator-Pmo",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
