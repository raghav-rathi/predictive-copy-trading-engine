"""winner_omega_ratio configs (batch 75).

Diagnostic only — no new trades. Pooled book rerun exactly as
batch 74 (cascade_filter_v2 configs verbatim, use_funding=False):
haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798120800000    # exclusive; 2026-12-24 14:00 UTC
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

# Omega thresholds in USD/trade (~$10k notional/book, so $5 ~ 5bp).
THRESHOLDS_USD = (0.0, 5.0, 10.0, 20.0)

# Gate (CALIBRATION.md): PASS iff pooled haircut Omega($5) >= 1.15
# AND Omega($20) >= 0.85.
GATE_MIN_OMEGA_5 = 1.15
GATE_MIN_OMEGA_20 = 0.85
GATE_MIN_TRADES = 30
