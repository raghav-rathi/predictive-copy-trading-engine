"""winner_intramonth_profile configs (batch 76).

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


# Week-of-month buckets by UTC day-of-month of entry; terciles split
# the month into early (1-10), mid (11-20), late (21-31).
WEEK_BUCKETS = ((1, 7), (8, 14), (15, 21), (22, 28), (29, 31))
TERCILE_BUCKETS = ((1, 10), (11, 20), (21, 31))

# Gate (CALIBRATION.md): PASS iff no week-of-month contributes >50%
# of pooled net AND at least 3 of 5 weeks are net-positive.
GATE_MAX_WEEK_SHARE = 0.50
GATE_MIN_POSITIVE_WEEKS = 3
GATE_MIN_TRADES = 30

