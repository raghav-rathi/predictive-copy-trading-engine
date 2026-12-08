"""Carry v3 execution model: ALO (post-only / maker) both legs.

Same cost model as carry_v2 (fixed a priori, NOT tuned to PnL):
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

Rotation rule (v3, stated in APR terms): switch coins only when
the replacement's expected APR beats the incumbent's by MORE
THAN 2x the rotation cost, where the rotation cost is expressed
as an APR drag over the 7-day hold horizon:

    rotation_cost_apr_pct = SWITCH_COST_USD / NOTIONAL
        x 8760 / HORIZON_HOURS x 100
        = $10.80 / $10,000 x 8760 / 168 x 100 = 5.63% APR
    rotation bar = 2 x 5.63% = 11.26 APR points.

So should_rotate() requires
    expected_apr(candidate 7d avg) - expected_apr(incumbent 7d avg)
        > 11.26 percentage points.
This is the same bar as v2's dollar rule (a >0.0013%/hr gap in
7d-average funding) restated in APR space — the v3 change is the
decision variable (expected APR, not raw rate gap), not a lower
bar. The 2x multiple prices the fact that a switch pays the
rotation cost twice over (exit + re-entry friction plus the new
leg's own adverse selection).

Sensitivities (reported by run_backtest.py, not assumed away):
  * Pure-maker (0% IOC fallback): leg cost 0.00020, open/close
    $4.00, switch $8.00.
  * All-taker (100% fallback): leg cost 0.00055, open/close
    $11.00, switch $22.00.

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
HOURS_PER_YEAR = 8760.0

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

# Rotation cost as an APR drag over one 7-day hold, and the bar
# (2x the cost) in APR points. See module docstring.
ROTATION_COST_APR_PCT = (
    SWITCH_COST_USD / NOTIONAL * HOURS_PER_YEAR / HORIZON_HOURS * 100.0
)  # 5.63% APR
ROTATION_BAR_APR_PCT = ROTATION_COST_MULTIPLE * ROTATION_COST_APR_PCT
# 11.26 APR points

# Sensitivity cost models (same leg counts, different leg cost).
PURE_MAKER_LEG_COST = MAKER_LEG_COST  # 0.00020
PURE_MAKER_OPEN_CLOSE_USD = LEGS_PER_OPEN_CLOSE * NOTIONAL * PURE_MAKER_LEG_COST
PURE_MAKER_SWITCH_USD = LEGS_PER_SWITCH * NOTIONAL * PURE_MAKER_LEG_COST
ALL_TAKER_LEG_COST = TAKER_LEG_COST  # 0.00055
ALL_TAKER_OPEN_CLOSE_USD = LEGS_PER_OPEN_CLOSE * NOTIONAL * ALL_TAKER_LEG_COST
ALL_TAKER_SWITCH_USD = LEGS_PER_SWITCH * NOTIONAL * ALL_TAKER_LEG_COST


def leg_cost_usd(notional: float = NOTIONAL, legs: int = 1) -> float:
    """Blended maker/IOC-fallback cost of ``legs`` legs at ``notional``."""
    return legs * notional * BLENDED_LEG_COST


def expected_apr_pct(mean_hourly_rate: float) -> float:
    """Expected APR (%) implied by a mean hourly funding rate."""
    return mean_hourly_rate * HOURS_PER_YEAR * 100.0


def rotation_gain_usd(candidate_7d: float, incumbent_7d: float) -> float:
    """Expected funding gain of rotating, over the 7-day horizon."""
    return (candidate_7d - incumbent_7d) * HORIZON_HOURS * NOTIONAL


def should_rotate(candidate_7d: float, incumbent_7d: float) -> bool:
    """True only when the replacement's expected APR beats the
    incumbent's by more than 2x the rotation cost (11.26 APR
    points). NaN inputs never rotate."""
    if candidate_7d is None or incumbent_7d is None:
        return False
    try:
        cand = float(candidate_7d)
        inc = float(incumbent_7d)
    except (TypeError, ValueError):
        return False
    import math

    if math.isnan(cand) or math.isnan(inc):
        return False
    return (
        expected_apr_pct(cand) - expected_apr_pct(inc)
        > ROTATION_BAR_APR_PCT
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
