"""winner_sterling_burke_ratio configs (batch 79).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_kelly_fraction_audit (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798466400000    # exclusive; 2026-12-28 14:00 UTC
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

# Daily equity base (CALIBRATION.md): $10,000 + cumulative net
# PnL by exit day. Annualization over span_days / 365.25.
BASE_EQUITY_USD = 10_000.0
DAYS_PER_YEAR = 365.25
STERLING_TOP_K = 3

# Gate (CALIBRATION.md, pre-registered): PASS iff Sterling >= 1.0
# AND Burke >= 1.0 (haircut). Fails closed <30 trades.
GATE_MIN_STERLING = 1.0
GATE_MIN_BURKE = 1.0
GATE_MIN_TRADES = 30
