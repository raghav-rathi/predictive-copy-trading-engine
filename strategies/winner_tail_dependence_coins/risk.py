"""winner_tail_dependence_coins configs (batch 76).

Diagnostic only — no new trades. Pooled book rerun exactly as
batch 75 (cascade_filter_v2 configs verbatim, use_funding=False):
haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798207200000    # exclusive; 2026-12-25 14:00 UTC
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

# Daily PnL by coin (UTC exit date, zero-filled across window
# days); a worst-decile day is daily PnL <= its 10th percentile.
TAIL_QUANTILE = 0.10
# Under independence two coins share a worst-decile day on
# 0.10 * 0.10 = 1% of days.
INDEPENDENCE_RATE = 0.01

# Gate (CALIBRATION.md): PASS iff the max pairwise joint
# worst-decile rate <= 2x independence (<=0.02 of days).
GATE_MAX_JOINT_RATE = 0.02
GATE_MAX_RATIO = 2.0
GATE_MIN_TRADES = 30
