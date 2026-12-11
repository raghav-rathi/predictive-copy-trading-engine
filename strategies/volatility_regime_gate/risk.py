"""Volatility regime gate risk/cost configs (batch 62).

The gate masks entries only; it introduces no new RiskConfig.
Both books (ungated baseline and low-vol-gated rerun) reuse the
cascade_filter_v2 configs verbatim — each underlying's own
stops/trails/max-hold/sizing with only fee+slippage replaced:

    haircut model (primary): 0.015% maker fee/side + 0.03%
        adverse-selection haircut/side = 9bp round trip.
    taker model (sensitivity): 0.045% fee/side + 0.01%
        slippage/side = 11bp round trip.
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
