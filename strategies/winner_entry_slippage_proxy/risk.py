"""Winner entry-slippage-proxy configs (batch 68).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_monthly_stability (cascade_filter_v2 configs verbatim,
use_funding=False in the harness): haircut 9bp RT primary, taker
11bp sensitivity. Gate thresholds fixed a priori in CALIBRATION.md.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797516000000    # exclusive; 2026-12-17 14:00 UTC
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

# Gate (CALIBRATION.md): mean adverse next-open move <= 3bp
# (the per-side haircut budget) AND p90 adverse <= 15bp.
GATE_MAX_MEAN_ADVERSE_BP = 3.0
GATE_MAX_P90_ADVERSE_BP = 15.0

