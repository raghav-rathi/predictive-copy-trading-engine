"""winner_funding_at_entry_split configs (batch 80).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_gain_to_pain_ratio (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798552800000    # exclusive; 2026-12-29 14:00 UTC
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

N_TERCILES = 3
# Entry-hour funding lookup: exact t, else last rate <= entry
# within this tolerance (ms); otherwise excluded and counted.
FUNDING_LOOKUP_TOLERANCE_MS = 3_600_000

# Gate (CALIBRATION.md, pre-registered): PASS iff both funding-sign
# buckets have positive expectancy and >=30 trades each.
GATE_MIN_BUCKET_TRADES = 30
