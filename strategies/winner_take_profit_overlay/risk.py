"""Winner take-profit-overlay configs (batch 66).

Overlay study only — no new RiskConfig, no new trades. Pooled
dow+hammer book rerun exactly as winner_drawdown_anatomy
(cascade_filter_v2 configs verbatim; only fee+slippage replaced):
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

# Fixed take-profit thresholds swept, in bp of entry notional.
TP_THRESHOLDS_BP = (50.0, 75.0, 100.0, 150.0)

# Gate (CALIBRATION.md): best TP cell (by net, haircut) improves
# pooled net >= 5% AND PF >= +0.05 vs baseline AND alters >= 50
# trades.
GATE_MIN_NET_IMPROVEMENT_FRAC = 0.05
GATE_MIN_PF_IMPROVEMENT = 0.05
GATE_MIN_TRADES_ALTERED = 50
