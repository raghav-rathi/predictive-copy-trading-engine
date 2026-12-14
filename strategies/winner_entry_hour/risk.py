"""Winner entry-hour configs (batch 65).

Diagnostic only — no new RiskConfig, no new trades. Pooled
dow+hammer book rerun exactly as winner_coin_split
(cascade_filter_v2 configs verbatim; only fee+slippage replaced):
haircut 9bp RT primary, taker 11bp sensitivity. Gate thresholds
fixed a priori in CALIBRATION.md.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797256800000    # exclusive; 2026-12-14 14:00 UTC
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

# Gate (CALIBRATION.md): >= 3 of 4 six-hour UTC blocks with
# >= 30 trades net-positive AND largest block < 60% of pooled net.
GATE_MIN_POSITIVE_BLOCKS = 3
GATE_MAX_BLOCK_NET_SHARE = 0.60
MIN_BLOCK_TRADES = 30
BLOCKS = ((0, 6, "00-05Z"), (6, 12, "06-11Z"),
          (12, 18, "12-17Z"), (18, 24, "18-23Z"))
