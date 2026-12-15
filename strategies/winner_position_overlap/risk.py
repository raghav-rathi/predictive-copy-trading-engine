"""Winner position-overlap configs (batch 66).

Diagnostic only — no new RiskConfig, no new trades. Pooled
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

# Gate (CALIBRATION.md): max concurrency <= 4 AND >= 25% of
# window time flat. Base is the $60k pooled book (6 x $10k).
BASE_EQUITY_USD = 60_000.0
GATE_MAX_CONCURRENCY = 4
GATE_MIN_FLAT_SHARE = 0.25
EXPOSURE_THRESHOLDS_USD = (30_000.0, 60_000.0)
