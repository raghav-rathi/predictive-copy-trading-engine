"""winner_kelly_fraction_audit configs (batch 78).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_sprt_forward (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate threshold fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798380000000    # exclusive; 2026-12-27 14:00 UTC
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

# Stake scaling (CALIBRATION.md): bankroll multiplier per trade
# = 1 + f * (net_pnl_i / RISK_UNIT_USD), $100 = 1% risk unit on
# a $10k book. Grid f in [0, 2] step 0.01.
RISK_UNIT_USD = 100.0
GRID_F_MAX = 2.0
GRID_F_STEP = 0.01

# Gate (CALIBRATION.md): PASS iff binary Kelly f* in (0, 0.25]
# AND empirical growth at half the growth-optimal f is > 0.
GATE_F_STAR_MAX = 0.25
GATE_MIN_TRADES = 30
