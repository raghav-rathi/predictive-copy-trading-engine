"""Balance of Power engine: registration + re-exports.

Distinct from strategies/balance_of_power (the SMA(14)-smoothed
control-shift variant): this is the Livshin oscillator under
the short slug ``bop``, smoothed with EMA(14), with the house
3xATR trail and a 48-bar max hold.
"""

from strategies.base import StrategySpec
from strategies.bop import indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Balance of Power (Livshin)",
        slug="bop",
        description=(
            "Balance of Power (Igor Livshin): raw BOP = "
            "(close - open) / (high - low), smoothed with "
            "EMA(14); LONG on a cross above zero, SHORT on a "
            "cross below zero, exit on the opposite cross. "
            "2xATR stop, 3xATR trail, 48-bar max hold."
        ),
        source_name="Balance of Power — Igor Livshin",
        source_url="https://www.investopedia.com/terms/b/balanceofpower.asp",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
