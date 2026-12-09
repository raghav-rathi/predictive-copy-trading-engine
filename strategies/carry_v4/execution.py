"""Carry v4 execution model: HONEST spot-leg costs (batch 60).

The v2/v3 APRs were UPPER BOUNDS: the spot leg's cost was never
modelled (the perp leg carried a blended maker/IOC-fallback cost
and the spot leg was free). This unit models both legs at maker
rates, from the live Nov 21, 2026 snapshot
(https://hyperliquidguide.com/guides/trading/
hyperliquid-funding-rate-arbitrage): spot maker 4.0bp vs perp
maker 1.5bp.

Per LEG CHANGE (one open or one close of the carry = both legs
change once):

    spot maker 4.0bp + perp maker 1.5bp = 5.5bp
    OPEN_CLOSE_COST_USD = $10,000 x 0.00055 = $5.50

A round trip (open + close) is 2 leg changes = 11bp = $11.00.
A switch (close one direction, open the other) is also 2 leg
changes = $11.00. There is NO IOC/taker fallback fraction in the
primary model: a maker order that does not fill is a missed
deployment, not a taker fill — the backtest assumes every
deployment fills at maker, and the missed-fill risk is flagged
as a caveat, not priced as taker volume.

Sensitivity (reported, not assumed away): SPOT-FREE repricing —
the perp leg only (1.5bp per leg change, $1.50 open/close) — which
reproduces the v2/v3 upper-bound axis and quantifies exactly what
the spot leg costs. If the primary model fails the gate while the
spot-free model passes it, the spot leg is the binding cost.

Minimum hold: 7 days (168h) after any open/switch before a close
or switch is allowed — a carry that churns daily is a taker
strategy wearing a maker costume (ledger exp. #1 spec, unchanged
from v2/v3).

Rotation (within a coin, direction flips only): a flip from
standard to reverse (or back) pays the switch cost and must clear
the same 2x-rotation-cost bar as v3's cross-coin rotation,
restated for the new costs: switch $11.00 over a 168h hold on
$10k = 5.74% APR drag, so the bar is 11.47 APR points. In
practice a flip also requires the opposite trigger to be ON, so
the bar is near-irrelevant — the trigger is the binding
condition, and the bar is kept for symmetry with v3.
"""

import math

NOTIONAL = 10_000.0
HOURS_PER_YEAR = 8760.0

# Honest maker costs, per leg change (both legs change once).
SPOT_MAKER_RATE = 0.00040   # 4.0bp — Hyperliquid spot maker
PERP_MAKER_RATE = 0.00015   # 1.5bp — Hyperliquid perp maker
LEG_CHANGE_COST_RATE = SPOT_MAKER_RATE + PERP_MAKER_RATE  # 0.00055 (5.5bp)
# Round trip = 2 leg changes = 11bp (matches the task's "11bp
# maker-only RT").
ROUND_TRIP_COST_RATE = 2.0 * LEG_CHANGE_COST_RATE  # 0.0011

OPEN_CLOSE_COST_USD = NOTIONAL * LEG_CHANGE_COST_RATE  # $5.50
SWITCH_COST_USD = 2.0 * OPEN_CLOSE_COST_USD  # $11.00 (close + open)

MIN_HOLD_HOURS = 168  # 7 days

# Rotation/flip bar in APR points (2x the switch cost as an APR
# drag over one 7-day hold), same construction as v3.
ROTATION_COST_APR_PCT = (
    SWITCH_COST_USD / NOTIONAL * HOURS_PER_YEAR / MIN_HOLD_HOURS * 100.0
)  # 5.74% APR
ROTATION_BAR_APR_PCT = 2.0 * ROTATION_COST_APR_PCT  # 11.47 APR points

# Sensitivity: spot leg free (perp-maker only) — the v2/v3
# upper-bound axis. Same leg counts, only the rate changes.
SPOT_FREE_LEG_CHANGE_RATE = PERP_MAKER_RATE  # 0.00015 (1.5bp)
SPOT_FREE_OPEN_CLOSE_USD = NOTIONAL * SPOT_FREE_LEG_CHANGE_RATE  # $1.50
SPOT_FREE_SWITCH_USD = 2.0 * SPOT_FREE_OPEN_CLOSE_USD  # $3.00


def leg_change_cost_usd(notional: float = NOTIONAL) -> float:
    """Cost of one leg change (open or close) at ``notional``."""
    return notional * LEG_CHANGE_COST_RATE


def expected_apr_pct(mean_hourly_rate: float) -> float:
    """Expected APR (%) implied by a mean hourly funding rate."""
    return float(mean_hourly_rate) * HOURS_PER_YEAR * 100.0


def should_flip(candidate_30d: float, incumbent_30d: float) -> bool:
    """True only when the replacement direction's expected APR beats
    the incumbent's by more than 2x the switch cost (11.47 APR
    points). The caller also requires the opposite trigger to be
    ON; this is the cost bar alone. NaN inputs never flip."""
    if candidate_30d is None or incumbent_30d is None:
        return False
    try:
        cand = float(candidate_30d)
        inc = float(incumbent_30d)
    except (TypeError, ValueError):
        return False
    if math.isnan(cand) or math.isnan(inc):
        return False
    return (
        expected_apr_pct(cand) - expected_apr_pct(inc)
        > ROTATION_BAR_APR_PCT
    )
