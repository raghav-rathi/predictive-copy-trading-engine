"""Volume Price Confirmation Indicator (VPCI): registration + re-exports."""

from strategies.vpci import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Volume Price Confirmation Indicator",
        slug="vpci",
        description="Volume Price Confirmation Indicator (VPCI, Buff Dormeier, 2007 Dow Award): VWMA(20) - SMA(20) is the price confirmation VPC; VPR = VWMA(5)/SMA(5); VM = SMA(volume, 5)/SMA(volume, 20); VPCI = VPC * VPR * VM with a VWMA(VPCI, 5) signal line. Long on VPCI crossing above its signal line while VPCI > 0, short on a cross below while VPCI < 0; exit on the opposite cross; plus the harness stop/trail.",
        source_name="Volume Price Confirmation Indicator (LuxAlgo VPCI)",
        source_url="https://www.luxalgo.com/library/concept/vpci/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
