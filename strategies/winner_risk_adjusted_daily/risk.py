"""winner_risk_adjusted_daily configs (batch 69).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_pnl_concentration (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797602400000    # exclusive; 2026-12-18 14:00 UTC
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

# Gate (CALIBRATION.md): annualised daily Sortino >= 1.0 AND
# Calmar (annualised return / max DD) >= 1.0 on the $60k base
# (6 sub-books x $10k).
GATE_MIN_SORTINO = 1.0
GATE_MIN_CALMAR = 1.0
BASE_EQUITY_USD = 60_000.0
DAYS_PER_YEAR = 365.0

