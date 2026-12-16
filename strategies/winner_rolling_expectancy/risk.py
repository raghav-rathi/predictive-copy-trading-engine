"""Winner rolling-expectancy configs (batch 67).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_funding_cost_audit (cascade_filter_v2 configs verbatim,
use_funding=False in the harness): haircut 9bp RT primary, taker
11bp sensitivity. Gate thresholds fixed a priori in CALIBRATION.md.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797429600000    # exclusive; 2026-12-16 14:00 UTC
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

# Rolling windows over exit-time-ordered pooled trades.
WINDOW_TRADES = 60
STEP_TRADES = 10

# Gate (CALIBRATION.md): >=80% of windows have positive expectancy
# AND the final window's expectancy > 0.
GATE_MIN_FRAC_POSITIVE_WINDOWS = 0.80
