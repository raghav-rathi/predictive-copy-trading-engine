"""Fine cost-curve core for the registry winners (batch 63).

Sweeps round-trip cost on the pooled day_of_week_effect + hammer
book over the primary grid 0..30bp, with a pre-registered bracket
extension (35..50bp + 0.5bp refinement) so the breakeven is
interpolated, not extrapolated. Cost split and breakeven estimator
are reused verbatim from batch 61's cost_breakeven unit, so the
reconciliation against its 45.44bp print isolates the window
extension. Gate pre-registered in CALIBRATION.md: PASS only if
combined breakeven >= 15bp RT. Paper only.
"""

from strategies.cost_breakeven import risk as _cb_risk
from strategies.cost_breakeven import sweep as _sweep

START_MS = 1773525600000
END_MS = 1797084000000  # exclusive; last bar 2026-12-12 13:00 UTC
BATCH61_END_MS = 1796911200000  # batch 61 window end, for reconciliation
BATCH61_BREAKEVEN_BP = 45.44  # combined print, cost_breakeven/results.json
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")

PRIMARY_GRID_BP = [0.0, 3.0, 5.0, 7.0, 9.0, 11.0, 15.0, 20.0, 30.0]
EXTENSION_GRID_BP = [35.0, 40.0, 45.0, 50.0]
GATE_BREAKEVEN_BP = 15.0

WARMUPS = _cb_risk.WARMUPS


def risk_for_rt(slug: str, rt_bp: float):
    """Underlying repriced to rt_bp round-trip cost (batch-61 split).

    Maker fee fixed 1.5bp/side; slippage/haircut per side =
    RT/2 - 1.5bp. Harness sees only the per-side sum RT/2.
    """
    return _cb_risk.risk_for_rt(slug, rt_bp)


def slippage_bp_per_side(rt_bp: float) -> float:
    return _cb_risk.slippage_bp_per_side(rt_bp)


def breakeven_rt_bp(points):
    """Interpolated RT bp where net = 0 (batch-61 estimator)."""
    return _sweep.breakeven_rt_bp(points)


def sign_change_bracket(points):
    return _sweep.sign_change_bracket(points)


def summarise_trades(trades) -> dict:
    return _sweep.summarise_trades(trades)


def is_monotone_decreasing(points) -> bool:
    """Net non-increasing in RT cost (curve sanity check)."""
    pts = sorted((float(rt), float(net)) for rt, net in points)
    return all(b <= a for (_, a), (_, b) in zip(pts, pts[1:]))


def evaluate_gate(breakeven_bp, net_at_zero_bp: float) -> dict:
    """Pre-registered gate: combined breakeven >= 15bp.

    breakeven None with net still positive at the most expensive
    swept point passes (breakeven beyond the sweep); net already
    nonpositive at 0bp fails closed.
    """
    beyond = breakeven_bp is None and net_at_zero_bp > 0
    return {
        "breakeven_rt_bp": breakeven_bp,
        "breakeven_beyond_sweep": bool(beyond),
        "gate_bp": GATE_BREAKEVEN_BP,
        "passes": bool(net_at_zero_bp > 0
                       and (beyond or breakeven_bp >= GATE_BREAKEVEN_BP)),
    }


# Default spec risk: haircut model (9bp RT) on day_of_week_effect.
RISK = risk_for_rt("day_of_week_effect", 9.0)
WARMUP = max(WARMUPS.values())
