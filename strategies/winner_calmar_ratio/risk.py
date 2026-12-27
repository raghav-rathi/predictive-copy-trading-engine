"""winner_calmar_ratio configs (batch 78).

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

DAY_MS = 86_400_000
# Capital base: 3 books x $10k (one $10k book per coin).
CAPITAL_USD = 30_000.0
STERLING_PENALTY = 0.10  # Sterling-style: ann / (maxDD% + 10%)

# Gate (CALIBRATION.md): PASS iff Calmar >= 1.0 (haircut).
GATE_MIN_CALMAR = 1.0
GATE_MIN_TRADES = 30
