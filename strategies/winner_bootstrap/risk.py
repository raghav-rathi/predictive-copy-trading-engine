"""Winner bootstrap risk/cost configs (batch 63).

The bootstrap introduces no new RiskConfig. The closed trades it
resamples come from the baseline winners book under the
cascade_filter_v2 maker-haircut configs verbatim — each
underlying's own stops/trails/max-hold/sizing with only
fee+slippage replaced:

    haircut model (primary, gated): 0.015% maker fee/side +
        0.03% adverse-selection haircut/side = 9bp round trip.

Taker configs are exposed for completeness but, per the
pre-registration in CALIBRATION.md, inference is on the haircut
book only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

RISK_DOWE_HAIRCUT = _filt_risk.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _filt_risk.RISK_HAMMER_HAIRCUT
RISK_DOWE_TAKER = _filt_risk.RISK_DOWE_TAKER
RISK_HAMMER_TAKER = _filt_risk.RISK_HAMMER_TAKER

# Default spec risk: haircut model on day_of_week_effect.
RISK = RISK_DOWE_HAIRCUT

WARMUP_DOWE = _dowe_risk.WARMUP
WARMUP_HAMMER = _hammer_risk.WARMUP
WARMUP = max(WARMUP_DOWE, WARMUP_HAMMER)
