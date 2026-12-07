"""Weekend-effect engine: registration + re-exports."""

from strategies.base import StrategySpec
from strategies.registry import register
from strategies.weekend_effect import indicators, risk, signals

SPEC = register(
    StrategySpec(
        name="Weekend Effect (Friday momentum into the weekend)",
        slug="weekend_effect",
        description=(
            "Calendar effect, weekend-only: enter Friday "
            "20:00 UTC in the direction of Friday's return "
            "(Friday 00:00 open -> Friday 19:00 close; long "
            "if positive, short if negative), exit Monday "
            "00:00 UTC. Skips the weekend if the Friday "
            "19:00 bar's 1h range exceeds 2x ATR(14). "
            "2xATR stop, 3xATR trail, 56-bar max hold."
        ),
        source_name="Weekend / Friday-momentum calendar effect — weekend session only (distinct from day_of_week_effect weekday legs)",
        source_url="https://mpra.ub.uni-muenchen.de/id/eprint/91429/contents",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "SPEC"]
