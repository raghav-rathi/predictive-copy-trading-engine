"""winner_rolling_sharpe_stability configs (batch 76).

Diagnostic only — no new trades. Pooled book rerun exactly as
batch 75 (cascade_filter_v2 configs verbatim, use_funding=False):
haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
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

# Daily PnL (UTC exit date, zero-filled across window days) on a
# $30k book (3 coins x ~$10k); Sharpe annualised with sqrt(365).
BASE_EQUITY_USD = 30_000.0
DAYS_PER_YEAR = 365
ROLLING_WINDOWS_DAYS = (60, 90)

# Gate (CALIBRATION.md): PASS iff >=80% of rolling 90d windows
# have Sharpe > 0.
GATE_WINDOW_DAYS = 90
GATE_MIN_FRAC_POSITIVE = 0.80
GATE_MIN_TRADES = 30
