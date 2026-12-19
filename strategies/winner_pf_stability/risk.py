"""winner_pf_stability configs (batch 70).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_loss_concentration (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797688800000    # exclusive; 2026-12-19 14:00 UTC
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

# Rolling profit factor: 60-trade windows, step 10, exit order.
WINDOW_TRADES = 60
STEP_TRADES = 10
EX_TOP_WINS = 5

# Gate (CALIBRATION.md): >=70% of rolling windows PF > 1 AND
# median rolling PF >= 1.2. Windows overlap (step 10 < 60), so
# they are dependent samples, not independent trials.
GATE_MIN_SHARE_PF_GT_1 = 0.70
GATE_MIN_MEDIAN_PF = 1.2
