"""winner_jarque_bera_normality configs (batch 77).

Diagnostic only — no new trades. Pooled book rerun exactly as
batch 76 (cascade_filter_v2 configs verbatim, use_funding=False):
haircut 9bp RT primary, taker 11bp sensitivity.
Gate threshold fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798293600000    # exclusive; 2026-12-26 14:00 UTC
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

# Hill tail estimator: k = top 10% order statistics of each tail.
HILL_TAIL_FRACTION = 0.10
# Beyond-sigma share threshold, in population sigmas from the mean.
TAIL_SIGMAS = 2.0

# Gate (CALIBRATION.md): PASS iff Jarque-Bera p-value > 0.05
# (normality not rejected), haircut book.
GATE_MIN_JB_P_VALUE = 0.05
GATE_MIN_TRADES = 30
