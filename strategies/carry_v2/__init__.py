"""Carry v2: maker-executed, persistence-gated funding carry."""

from strategies.carry_v2 import backtest, execution, gate
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Carry v2",
        slug="carry_v2",
        description="Market-neutral funding carry v2 (NOT directional): hold one coin at a time as short perp + long spot, entered only when its trailing-24h mean funding exceeds 0.0025%/hr (2x the baseline interest component); both legs ALO/maker with a 20% IOC-taker fallback costed in; minimum 7-day hold; rotate only when the candidate's 7d average funding beats the incumbent's by more than 2x the switch cost over 168h; close to flat if the held coin's trailing-24h mean funding turns negative. Predicted-funding agreement (live Hyperliquid predictedFunding endpoint) is a live-only entry filter — no historical series exists, so the backtest validates persistence + rotation + maker costs without it.",
        source_name="Carry v2 (ledger exp. #1; pandabull Hyperliquid delta-neutral backtest; underhyper funding data)",
        source_url="https://www.pandabull.io/insights/read/hyperliquid-delta-neutral-backtest-funding-strategy",
        warmup_bars=execution.WARMUP,
        add_indicators=gate.add_indicators,
        add_signals=backtest.add_signals,
        risk=execution.RISK,
    )
)

__all__ = ["gate", "execution", "backtest", "SPEC"]
