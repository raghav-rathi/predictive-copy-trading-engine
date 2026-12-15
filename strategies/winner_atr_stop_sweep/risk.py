"""Winner ATR-stop-sweep configs (batch 66).

Sweep study only. Pooled dow+hammer book rerun exactly as
winner_drawdown_anatomy (cascade_filter_v2 configs verbatim;
haircut 9bp RT primary, taker 11bp sensitivity), varying ONLY
stop_atr_mult by scale factor. Both underlyings' baseline is
2.0xATR (day_of_week_effect/risk.py, hammer/risk.py). Gate
thresholds fixed a priori in CALIBRATION.md.
"""

from dataclasses import replace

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

BASELINE_STOP_ATR_MULT = 2.0
STOP_SCALE_FACTORS = (0.75, 1.0, 1.25, 1.5, 2.0)


def scaled_risk(base_risk, scale: float):
    """base_risk with stop_atr_mult scaled; nothing else touched."""
    return replace(base_risk,
                   stop_atr_mult=base_risk.stop_atr_mult * scale)


# Gate (CALIBRATION.md): some non-baseline scale beats baseline
# pooled net by >= 10% AND pooled PF by >= 0.05 (haircut).
GATE_MIN_NET_IMPROVEMENT_FRAC = 0.10
GATE_MIN_PF_IMPROVEMENT = 0.05
