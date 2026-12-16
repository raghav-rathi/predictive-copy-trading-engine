"""Winner return-moments configs (batch 67).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_funding_cost_audit (cascade_filter_v2 configs verbatim,
use_funding=False in the harness): haircut 9bp RT primary,
taker 11bp sensitivity. Gate thresholds fixed a priori in
CALIBRATION.md.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797429600000    # exclusive; 2026-12-16 14:00 UTC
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

# Gate (CALIBRATION.md, haircut): skew >= 0 AND excess kurtosis
# <= 10 AND worst trade >= -5x expectancy (mean net PnL/trade).
GATE_MIN_SKEW = 0.0
GATE_MAX_EXCESS_KURTOSIS = 10.0
GATE_WORST_TRADE_EXPECTANCY_MULT = 5.0
