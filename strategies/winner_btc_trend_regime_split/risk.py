"""winner_btc_trend_regime_split configs (batch 80).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_gain_to_pain_ratio (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate threshold fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798552800000    # exclusive; 2026-12-29 14:00 UTC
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

# BTC trend regime at trade ENTRY: trailing-30d BTC return from the
# candle cache. up > +5%, down < -5%, else flat. Entries with no
# 30d lookback in cache (first 30 days of window) are "unknown",
# reported, never gated, never clamped to a shorter lookback.
REGIME_LOOKBACK_MS = 30 * 24 * 3600 * 1000
REGIME_UP_THRESHOLD = 0.05
REGIME_DOWN_THRESHOLD = -0.05

# Gate (CALIBRATION.md, pre-registered): PASS iff both up and down
# regimes have positive expectancy with >=30 trades each (haircut).
# Flat (and unknown) reported, not gated. Fails closed otherwise.
GATE_MIN_TRADES_PER_REGIME = 30
