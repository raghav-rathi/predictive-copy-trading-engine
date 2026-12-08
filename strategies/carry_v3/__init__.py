"""Carry v3: maker-executed, persistence-gated funding carry."""

from strategies.carry_v3 import backtest, execution, gate
from strategies.base import StrategySpec
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Carry v3",
        slug="carry_v3",
        description="Market-neutral funding carry v3 (NOT directional): hold one coin at a time as short perp + long spot, entered only when its trailing-24h mean funding exceeds 0.0025%/hr (2x the baseline interest component) AND the current hour's funding rate exceeds that trailing-24h mean (rising funding — the v3 stricter gate; v2 entered on the mean alone and FAILED at 2.05% APR in batch 57); both legs ALO/maker with a 20% IOC-taker fallback costed in; minimum 7-day hold; rotate only when the replacement's expected APR beats the incumbent's by more than 2x the rotation cost (11.26 APR points); close to flat if the held coin's trailing-24h mean funding turns negative. Predicted-funding agreement (live Hyperliquid predictedFunding endpoint) is a live-only entry filter — no historical series exists, so the backtest validates persistence + rotation + maker costs without it.",
        source_name="Carry v3 (ledger exp. #1; pandabull Hyperliquid delta-neutral backtest; underhyper funding data)",
        source_url="https://www.pandabull.io/insights/read/hyperliquid-delta-neutral-backtest-funding-strategy",
        warmup_bars=execution.WARMUP,
        add_indicators=gate.add_indicators,
        add_signals=backtest.add_signals,
        risk=execution.RISK,
    )
)

__all__ = ["gate", "execution", "backtest", "SPEC"]
