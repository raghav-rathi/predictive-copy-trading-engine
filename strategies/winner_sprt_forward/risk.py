"""winner_sprt_forward configs (batch 77).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_forward_power (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate threshold fixed a priori in CALIBRATION.md. Paper only.
"""

import math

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

# Forward OOS state entering batch 77 (forward_paper_v18, day 18):
# 16 closed trades, cumulative net -$1,180.22 (exact ledger value).
FORWARD_N = 16
FORWARD_CUM_USD = -1180.2206699729713
HORIZONS = (20, 30, 50)

# SPRT error rates and Wald boundaries: A = ln((1-beta)/alpha),
# B = ln(beta/(1-alpha)); alpha = beta = 0.05 gives +/- ln(19).
ALPHA = 0.05
BETA = 0.05
BOUNDARY_A = math.log((1.0 - BETA) / ALPHA)
BOUNDARY_B = math.log(BETA / (1.0 - ALPHA))

# Gate (CALIBRATION.md): PASS iff LLR > B, i.e. the forward evidence
# is not yet decisive against the book at alpha = beta = 0.05.
GATE_MIN_TRADES = 30
