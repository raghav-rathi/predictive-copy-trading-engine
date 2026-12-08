"""Cost models for the execution-layer A/B v2 (batch 59).

Identical models to batch 57 (`strategies/execution_ab/cost_models.py`)
so the two windows are directly comparable — the models did not change,
the window did. The harness (`strategies/backtest.py run_backtest`)
charges ``(fee_rate + slippage_rate)`` per side on entry + exit
notionals, so the round-trip cost of a model is
``2 * (fee_rate + slippage_rate)``.

Models
------
taker
    fee_rate=0.00045, slippage_rate=0.0001 -> 11bp round trip.
    The honest taker model every batch 11-56 used (Hyperliquid
    base taker 0.045%/side + ~1bp/side slippage).
maker_naive
    fee_rate=0.00015, slippage_rate=0.0 -> 3bp round trip.
    Post-only fills at the touch with no adverse selection.
    Optimistic by construction; an upper bound on what maker
    execution can save, not a forecast.
maker_haircut
    fee_rate=0.00015, slippage_rate=0.0003/side -> 9bp round
    trip. The graduation model. The 3bp/side slippage is the
    adverse-selection haircut, calibrated from Zhai (2026):
    top-ventile ("toxic") wallets' aggressive orders show
    ~+3.11bp 10-second markouts after controls, i.e. a maker
    resting against informed flow is adversely selected by
    roughly that amount. Batch 59 re-checks the calibration
    against the measured markouts in
    `strategies/markout_universe/results.json` — see
    CALIBRATION.md. Verdict: 3bp/side still holds.
maker_haircut_2bp
    fee_rate=0.00015, slippage_rate=0.0002/side -> 7bp round
    trip. Sensitivity variant of the haircut model, reported
    alongside the 3bp haircut so the verdict is not hostage
    to one calibration choice.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from strategies.base import RiskConfig

BP = 10_000  # one basis point = 1/10000


@dataclass(frozen=True)
class CostModel:
    """A fee + slippage pair, charged per side by the harness."""

    name: str
    fee_rate: float
    slippage_rate: float
    description: str

    @property
    def round_trip_bp(self) -> float:
        """Round-trip cost in basis points: 2 * (fee + slip) * 10000."""
        return 2.0 * (self.fee_rate + self.slippage_rate) * BP

    @property
    def per_side_bp(self) -> float:
        return (self.fee_rate + self.slippage_rate) * BP


TAKER = CostModel(
    name="taker",
    fee_rate=0.00045,
    slippage_rate=0.0001,
    description="Hyperliquid base taker 0.045%/side + 1bp/side slippage (11bp round trip).",
)

MAKER_NAIVE = CostModel(
    name="maker_naive",
    fee_rate=0.00015,
    slippage_rate=0.0,
    description="Post-only maker 0.015%/side, fills at the touch, no adverse selection (3bp round trip). Optimistic bound.",
)

MAKER_HAIRCUT = CostModel(
    name="maker_haircut",
    fee_rate=0.00015,
    slippage_rate=0.0003,
    description="Maker 0.015%/side + 3bp/side adverse-selection haircut (9bp round trip). Graduation model; see CALIBRATION.md.",
)

MAKER_HAIRCUT_2BP = CostModel(
    name="maker_haircut_2bp",
    fee_rate=0.00015,
    slippage_rate=0.0002,
    description="Maker 0.015%/side + 2bp/side haircut (7bp round trip). Sensitivity variant of maker_haircut.",
)

#: The three models of the A/B, in table order.
COST_MODELS = (TAKER, MAKER_NAIVE, MAKER_HAIRCUT)

#: Sensitivity model, reported alongside the A/B, not a fourth arm.
SENSITIVITY_MODEL = MAKER_HAIRCUT_2BP

ALL_MODELS = COST_MODELS + (SENSITIVITY_MODEL,)


def with_costs(base_risk: RiskConfig, model: CostModel) -> RiskConfig:
    """Return a copy of ``base_risk`` with only fee/slippage overridden.

    Every other risk parameter (stops, trail, max hold, sizing,
    leverage, allowed sides) is kept identical, so the A/B
    measures execution cost and nothing else.
    """
    return replace(
        base_risk, fee_rate=model.fee_rate, slippage_rate=model.slippage_rate
    )


def round_trip_bp(fee_rate: float, slippage_rate: float) -> float:
    """Round-trip cost in basis points for a fee/slippage pair."""
    return 2.0 * (fee_rate + slippage_rate) * BP
