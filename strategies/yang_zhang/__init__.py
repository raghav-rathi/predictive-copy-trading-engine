"""Yang-Zhang volatility-expansion engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.yang_zhang import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Yang-Zhang Volatility Expansion",
        slug="yang_zhang",
        description=(
            "Yang-Zhang (2000) realized volatility: overnight "
            "variance ln(O/C_prev)^2 plus k-weighted "
            "open-to-close variance ln(C/O)^2 plus (1-k)-weighted "
            "Rogers-Satchell variance, k = 0.34 / (1.34 + "
            "(n+1)/(n-1)) with n = 20, each term clipped at "
            "zero and averaged over 20 bars. Enter when "
            "realized vol crosses ABOVE its 60-bar SMA "
            "(volatility expansion) in the direction of the "
            "EMA(20) trend -- long if close > EMA20, short if "
            "close < EMA20. Exit on vol crossing back below its "
            "SMA or the close crossing the wrong side of EMA20; "
            "2xATR stop, 3xATR trail, 72-bar max hold."
        ),
        source_name="Yang-Zhang volatility estimator (2000)",
        source_url="https://www.luxalgo.com/library/concept/yang-zhang-estimator/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
