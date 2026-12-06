"""Carry v2 execution model: ALO (post-only / maker) both legs.

Cost model (fixed a priori, NOT tuned to PnL):
  * Maker (ALO fills): fee 0.00015/side + slippage 0.00005/side
    = 0.00020 per leg. Hyperliquid base maker fee is 0.015%.
  * IOC-cap fallback: 20% of leg volume is assumed to fall back to
    taker (fee 0.00045/side + slippage 0.0001/side = 0.00055/leg).
    This is an ASSUMPTION (see CALIBRATION.md): it prices the
    adverse-selection / non-fill risk of post-only orders instead
    of pretending every ALO order fills at the maker rate.
  * Blended per-leg cost = 0.8 x 0.00020 + 0.2 x 0.00055 = 0.00027.

Leg counts mirror delta_neutral_funding_farm: open from flat /
close to flat = 2 legs (short perp + long spot), switch = 4 legs.

    OPEN_CLOSE_COST_USD = 2 x $10,000 x 0.00027 = $5.40
    SWITCH_COST_USD     = 4 x $10,000 x 0.00027 = $10.80

Rotation rule (ledger exp. #1): rotate only when
    (candidate 7d avg - incumbent 7d avg) x 168h x $10,000
        > 2 x SWITCH_COST_USD  (= $21.60),
i.e. the candidate must beat the incumbent by more than
$21.60 / (168 x $10,000) = 1.2857e-05 per hour (~11.26 APY
points) over the 7-day horizon. The 2x multiple prices the
fact that a switch pays the rotation cost twice over (exit +
re-entry friction plus the new leg's own adverse selection).

Minimum hold: 7 days (168h) after any open/switch before a
close or switch is allowed. The hold exists to keep the maker
execution honest — a carry that churns daily is a taker
strategy wearing a maker costume.
"""

from strategies.base import RiskConfig

NOTIONAL = 10_000.0
AVG_HOURS = 168
HORIZON_HOURS = 168  # rotation payoff horizon: one 7-day hold
MIN_HOLD_HOURS = 168  # 7 days

MAKER_FEE_RATE = 0.00015
MAKER_SLIPPAGE_RATE = 0.00005
TAKER_FEE_RATE = 0.00045
TAKER_SLIPPAGE_RATE = 0.0001
IOC_FALLBACK_FRAC = 0.20  # assumed share of leg volume filled taker

MAKER_LEG_COST = MAKER_FEE_RATE + MAKER_SLIPPAGE_RATE  # 0.00020
TAKER_LEG_COST = TAKER_FEE_RATE + TAKER_SLIPPAGE_RATE  # 0.00055
BLENDED_LEG_COST = (
    (1.0 - IOC_FALLBACK_FRAC) * MAKER_LEG_COST
    + IOC_FALLBACK_FRAC * TAKER_LEG_COST
)  # 0.00027

LEGS_PER_OPEN_CLOSE = 2
LEGS_PER_SWITCH = 4
OPEN_CLOSE_COST_USD = LEGS_PER_OPEN_CLOSE * NOTIONAL * BLENDED_LEG_COST
SWITCH_COST_USD = LEGS_PER_SWITCH * NOTIONAL * BLENDED_LEG_COST
ROTATION_COST_MULTIPLE = 2.0
ROTATION_GAIN_THRESHOLD_USD = ROTATION_COST_MULTIPLE * SWITCH_COST_USD
# Rate gap that clears the rotation bar, per hour:
ROTATION_GAP_RATE = ROTATION_GAIN_THRESHOLD_USD / (HORIZON_HOURS * NOTIONAL)


def leg_cost_usd(notional: float = NOTIONAL, legs: int = 1) -> float:
    """Blended maker/IOC-fallback cost of ``legs`` legs at ``notional``."""
    return legs * notional * BLENDED_LEG_COST


def rotation_gain_usd(candidate_7d: float, incumbent_7d: float) -> float:
    """Expected funding gain of rotating, over the 7-day horizon."""
    return (candidate_7d - incumbent_7d) * HORIZON_HOURS * NOTIONAL


def should_rotate(candidate_7d: float, incumbent_7d: float) -> bool:
    """True only when the rotation gain beats 2x the switch cost."""
    return rotation_gain_usd(candidate_7d, incumbent_7d) > (
        ROTATION_GAIN_THRESHOLD_USD
    )


# Registration-only config: the carry does not use the directional
# harness, so stops/trail/target are off and sizing is fixed.
RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=2.0,
    trail_atr_mult=None,
    target_atr_mult=None,
    max_hold_bars=None,
    risk_frac=0.01,
    max_leverage=1.0,
    fee_rate=MAKER_FEE_RATE,
    slippage_rate=MAKER_SLIPPAGE_RATE,
    allow_longs=True,
    allow_shorts=False,
)

WARMUP = AVG_HOURS  # one full 7-day averaging window
