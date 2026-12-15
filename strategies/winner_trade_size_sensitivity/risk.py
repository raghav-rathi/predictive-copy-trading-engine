"""Winner trade-size sensitivity configs (batch 66).

Reruns the pooled book at scaled position size: ONLY
RiskConfig.risk_frac is scaled (0.01 -> 0.005 / 0.02); the 3x
max_leverage cap and all exits are unchanged, so cap-binding at
2x and equity-relative compounding are the named deviation
sources. Haircut 9bp RT only (per CALIBRATION.md).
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
RISK = RISK_DOWE_HAIRCUT

WARMUP_DOWE = _dowe_risk.WARMUP
WARMUP_HAMMER = _hammer_risk.WARMUP
WARMUP = max(WARMUP_DOWE, WARMUP_HAMMER)

BASE_EQUITY_USD = 60_000.0  # 6 sub-books x $10k at 1x
SCALES = (0.5, 1.0, 2.0)


def scaled_risk(base_risk, scale: float):
    """Scale position size via risk_frac only; cap unchanged."""
    return replace(base_risk, risk_frac=base_risk.risk_frac * scale)


# Gate (CALIBRATION.md): 2x net within 5% of 2x baseline net AND
# 2x PF within 0.03 of baseline PF.
GATE_MAX_NET_DEVIATION_PCT = 5.0
GATE_MAX_PF_DEVIATION = 0.03
