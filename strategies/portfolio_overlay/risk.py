"""Risk configs for the portfolio overlay books.

Maker-with-adverse-selection-haircut model (the ledger graduation
model, primary): 1.5bp maker fee + 3.0bp haircut per side = 9bp
round trip, haircut booked as slippage. Each book keeps its
underlying's own RiskConfig (stops/trails/max-hold/sizing) with
only the cost rates replaced — identical books to the
cascade_filter_v2 "none" variant, on the batch-61 window.
"""

from dataclasses import replace

from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

MAKER_FEE_RATE = 0.00015   # 1.5bp/side
HAIRCUT_RATE = 0.00030     # 3.0bp/side adverse-selection haircut

BASE_RISKS = {
    "day_of_week_effect": _dowe_risk.RISK,
    "hammer": _hammer_risk.RISK,
}
WARMUPS = {
    "day_of_week_effect": _dowe_risk.WARMUP,
    "hammer": _hammer_risk.WARMUP,
}


def _haircut(risk):
    return replace(risk, fee_rate=MAKER_FEE_RATE, slippage_rate=HAIRCUT_RATE)


RISKS = {slug: _haircut(r) for slug, r in BASE_RISKS.items()}

# Default spec risk: haircut model on day_of_week_effect.
RISK = RISKS["day_of_week_effect"]
WARMUP = 60  # max(dowe 30, hammer 60)
