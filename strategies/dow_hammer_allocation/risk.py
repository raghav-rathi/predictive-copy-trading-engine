"""dow/hammer allocation configs (batch 66).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_drawdown_anatomy (cascade_filter_v2 configs verbatim):
haircut 9bp RT primary, taker 11bp sensitivity. Gate thresholds
fixed a priori in CALIBRATION.md.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797343200000    # exclusive; 2026-12-15 14:00 UTC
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

# Fixed dow-weight grid (hammer weight = 1 - dow weight); 0.5 is
# the current equal $30k/$30k baseline. Inverse-vol weights are
# computed in-sample in allocation.py, informational only.
BASE_EQUITY_USD = 60_000.0  # 6 sub-books x $10k
DOW_WEIGHTS = (0.25, 0.50, 0.75, 1.0, 0.0)
BASELINE_DOW_WEIGHT = 0.50
# Gate (CALIBRATION.md): some non-baseline fixed allocation raises
# net/maxDD >= 15% vs baseline without cutting net > 10%.
GATE_MIN_RATIO_IMPROVEMENT = 0.15
GATE_MAX_NET_CUT = 0.10
