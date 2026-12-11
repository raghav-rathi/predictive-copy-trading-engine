"""Risk configs for drawdown_circuit_breaker books.

Maker-with-adverse-selection-haircut model (ledger graduation
model): 1.5bp maker fee + 3.0bp haircut per side = 9bp round trip,
via cascade_filter_v2's configs. Each book keeps its underlying's
own RiskConfig; only cost rates are replaced. The breaker itself is
an entry-level overlay on the pooled trade stream (breaker.py).
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

RISKS = {
    "day_of_week_effect": _filt_risk.RISK_DOWE_HAIRCUT,
    "hammer": _filt_risk.RISK_HAMMER_HAIRCUT,
}
WARMUPS = {
    "day_of_week_effect": _dowe_risk.WARMUP,
    "hammer": _hammer_risk.WARMUP,
}

RISK = RISKS["day_of_week_effect"]
WARMUP = max(WARMUPS.values())
