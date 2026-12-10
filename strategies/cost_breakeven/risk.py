"""Cost-split risk configs for the breakeven sweep.

The maker fee is held FIXED at 1.5bp/side (0.015%, the Hyperliquid
base maker schedule — a known quantity). All cost uncertainty is
loaded onto the slippage / adverse-selection haircut term, which is
varied per side to hit each round-trip target:

    slippage_bp_per_side = RT_bp / 2 - 1.5
    fee_rate             = 0.00015            (1.5bp/side, fixed)
    slippage_rate        = slippage_bp_per_side / 10_000

Reference points: RT 9bp  -> slippage 3.0bp/side (the ledger's
maker-with-haircut graduation model); RT 3bp -> slippage 0 (naive
maker); RT 0bp -> slippage -1.5bp/side (better-than-mid fill /
rebate — a curve anchor, not a claim such fills exist). The 11bp
point is the taker-equivalent total cost expressed in this split
(fee 1.5 + slippage 4.0 per side), NOT the taker fee schedule
itself (4.5 + 1.0); the harness only sees the sum, so net PnL at
11bp is identical either way.

Each config is the underlying's own RiskConfig with only fee_rate
and slippage_rate replaced — stops, trails, max holds, sizing and
leverage are the shipped registry values.
"""

from dataclasses import replace

from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

MAKER_FEE_BP_PER_SIDE = 1.5
MAKER_FEE_RATE = MAKER_FEE_BP_PER_SIDE / 10_000.0  # 0.00015

BASE_RISKS = {
    "day_of_week_effect": _dowe_risk.RISK,
    "hammer": _hammer_risk.RISK,
}
WARMUPS = {
    "day_of_week_effect": _dowe_risk.WARMUP,
    "hammer": _hammer_risk.WARMUP,
}


def slippage_bp_per_side(rt_bp: float) -> float:
    """Haircut/slippage per side implied by a round-trip cost target."""
    return rt_bp / 2.0 - MAKER_FEE_BP_PER_SIDE


def risk_for_rt(slug: str, rt_bp: float):
    """Underlying's RiskConfig repriced to `rt_bp` round-trip cost."""
    return replace(
        BASE_RISKS[slug],
        fee_rate=MAKER_FEE_RATE,
        slippage_rate=slippage_bp_per_side(rt_bp) / 10_000.0,
    )


# Default spec risk: haircut model (9bp RT) on day_of_week_effect.
RISK = risk_for_rt("day_of_week_effect", 9.0)
WARMUP = 60  # max(dowe 30, hammer 60)
