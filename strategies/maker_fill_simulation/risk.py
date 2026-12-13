"""Maker fill simulation risk/cost configs (batch 64).

Diagnostic only — introduces no new RiskConfig and no new trades.
The pooled dow+hammer book is rerun exactly as in winner_coin_split
(cascade_filter_v2 configs verbatim: each underlying's own
stops/trails/max-hold/sizing, only fee+slippage replaced), then each
baseline entry is replayed as a post-only (ALO) limit order:

    haircut model (primary): 0.015% maker fee/side + 0.03%
        adverse-selection haircut/side = 9bp round trip.
    taker model (sensitivity): 0.045% fee/side + 0.01%
        slippage/side = 11bp round trip.

The haircut model is the one under test here: it assumes maker
fills. This unit checks whether those fills were ever available.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797170400000    # exclusive; 2026-12-13 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")

# ALO limit rests for K bars starting with the baseline entry bar
# (the first bar after the signal bar, whose close sets the limit).
K_BARS = 4

RISK_DOWE_HAIRCUT = _filt_risk.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _filt_risk.RISK_HAMMER_HAIRCUT
RISK_DOWE_TAKER = _filt_risk.RISK_DOWE_TAKER
RISK_HAMMER_TAKER = _filt_risk.RISK_HAMMER_TAKER

# Default spec risk: haircut model on day_of_week_effect.
RISK = RISK_DOWE_HAIRCUT

WARMUP_DOWE = _dowe_risk.WARMUP
WARMUP_HAMMER = _hammer_risk.WARMUP
WARMUP = max(WARMUP_DOWE, WARMUP_HAMMER)
