"""Cascade filter v2 risk configs.

The comparison runs under the maker-with-adverse-selection-haircut
cost model (the ledger's graduation model — see repo-root AGENTS.md
"Fee math" and research review finding #5):

    haircut model:  0.015% maker fee/side + 0.03% adverse-selection
                    haircut/side = 0.045%/side = 9bp round trip.
    taker model:    0.045% fee/side + 0.01% slippage/side
                    = 0.055%/side = 11bp round trip (sensitivity).

Both are the underlying's own RiskConfig with only the fee and
slippage rates replaced (``dataclasses.replace``) — stops, trails,
max holds, sizing and leverage are identical to batch 57, so the
with/without/dir3 comparison differs ONLY in the entry veto and
the cost model. The haircut is booked as slippage because that is
what it is: the maker fill is worse than the mid by the adverse
selection the fill carries (Albers et al., arXiv 2502.18625).
"""

from dataclasses import replace

from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

# Maker-with-adverse-selection-haircut: 9bp round trip.
MAKER_FEE_RATE = 0.00015
HAIRCUT_RATE = 0.00030  # adverse-selection haircut, booked as slippage

# Taker: 11bp round trip (sensitivity only).
TAKER_FEE_RATE = 0.00045
TAKER_SLIPPAGE_RATE = 0.00010


def _haircut(risk):
    return replace(risk, fee_rate=MAKER_FEE_RATE, slippage_rate=HAIRCUT_RATE)


def _taker(risk):
    return replace(risk, fee_rate=TAKER_FEE_RATE, slippage_rate=TAKER_SLIPPAGE_RATE)


RISK_DOWE_HAIRCUT = _haircut(_dowe_risk.RISK)
RISK_HAMMER_HAIRCUT = _haircut(_hammer_risk.RISK)
RISK_DOWE_TAKER = _taker(_dowe_risk.RISK)
RISK_HAMMER_TAKER = _taker(_hammer_risk.RISK)

# Default spec risk: haircut model on day_of_week_effect.
RISK = RISK_DOWE_HAIRCUT

WARMUP = 60  # max(dowe 30, hammer 60) — covers the hammer EMA(50)
