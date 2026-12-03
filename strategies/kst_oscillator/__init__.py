"""Know Sure Thing (KST) oscillator: registration + re-exports."""

from strategies.kst_oscillator import indicators, risk, signals
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Know Sure Thing (KST) Oscillator",
        slug="kst_oscillator",
        description="Know Sure Thing (Martin Pring): KST is the weighted sum of four ROCs (10, 15, 20, 30 with weights 1, 2, 3, 4); the signal line is a 9-period SMA of KST. Long on KST crossing above its signal while KST < 0, short on cross below while KST > 0; exit on the opposite cross. Plus the harness stop/trail.",
        source_name="Know Sure Thing (Martin Pring)",
        source_url="https://school.stockcharts.com/doku.php?id=technical_indicators:know_sure_thing_kst",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
