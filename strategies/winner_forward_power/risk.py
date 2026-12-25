"""winner_forward_power configs (batch 76).

Diagnostic only — no new trades. Pooled book rerun exactly as
batch 75 (cascade_filter_v2 configs verbatim, use_funding=False):
haircut 9bp RT primary, taker 11bp sensitivity.
Gate threshold fixed a priori in CALIBRATION.md. Paper only.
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

# Forward OOS state entering batch 76 (forward_paper_v17, day 17):
# 15 closed trades, cumulative net -$1,077.55 (exact ledger value).
FORWARD_START_N = 15
FORWARD_START_CUM_USD = -1077.5529279914706
HORIZONS = (20, 30, 50)
N_PATHS = 50_000
BOOTSTRAP_SEED = 20261225
# One-sided t critical value, df=29, alpha=0.05 (power calc).
T_CRIT_DF29_5PCT = 1.699127

# Gate (CALIBRATION.md): PASS iff P(recover to cum > 0 by n=30)
# >= 0.20 under the in-sample bootstrap.
GATE_HORIZON = 30
GATE_MIN_P_RECOVER = 0.20
GATE_MIN_TRADES = 30
