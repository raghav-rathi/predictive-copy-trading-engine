"""winner_trade_spacing configs (batch 76).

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


# Inter-arrival gaps between pooled trade entries, in hours.
BURST_GAP_HOURS = 1.0        # share of gaps below this reported
LONG_GAP_HOURS = 7 * 24.0    # share of gaps above this reported

# Gate (CALIBRATION.md): PASS iff pooled entry-gap CV <= 1.20
# (Poisson arrivals have CV = 1; well above that = bursty).
GATE_MAX_CV = 1.20
GATE_MIN_TRADES = 30

