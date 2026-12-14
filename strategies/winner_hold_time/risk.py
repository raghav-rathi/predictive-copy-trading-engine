"""Winner hold-time configs (batch 65).

Diagnostic only — no new RiskConfig, no new trades. Pooled
dow+hammer book rerun exactly as winner_coin_split
(cascade_filter_v2 configs verbatim; only fee+slippage replaced):
haircut 9bp RT primary, taker 11bp sensitivity. Gate thresholds
fixed a priori in CALIBRATION.md.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797256800000    # exclusive; 2026-12-14 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")

RISK_DOWE_HAIRCUT = _filt_risk.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _filt_risk.RISK_HAMMER_HAIRCUT
RISK_DOWE_TAKER = _filt_risk.RISK_DOWE_TAKER
RISK_HAMMER_TAKER = _filt_risk.RISK_HAMMER_TAKER
RISK = RISK_DOWE_HAIRCUT

WARMUP_DOWE = _dowe_risk.WARMUP
WARMUP_HAMMER = _hammer_risk.WARMUP
WARMUP = max(WARMUP_DOWE, WARMUP_HAMMER)

# Gate (CALIBRATION.md): median hold >= 4h (slow-copy compatible)
# AND >= 3 hold buckets with >= 20 trades net-positive.
GATE_MIN_MEDIAN_HOLD_H = 4.0
GATE_MIN_POSITIVE_BUCKETS = 3
MIN_BUCKET_TRADES = 20
BUCKETS = ((0.0, 4.0, "<=4h"), (4.0, 12.0, "5-12h"),
           (12.0, 24.0, "13-24h"), (24.0, 72.0, "25-72h"),
           (72.0, float("inf"), ">72h"))
