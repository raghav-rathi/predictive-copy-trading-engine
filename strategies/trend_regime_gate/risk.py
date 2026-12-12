"""Trend gate risk/cost configs (batch 63): reused verbatim from
volatility_regime_gate/risk.py (maker-haircut 9bp RT primary,
taker 11bp RT sensitivity; underlyings' own stops/sizing)."""

from strategies.volatility_regime_gate import risk as _vol_risk

RISK_DOWE_HAIRCUT = _vol_risk.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _vol_risk.RISK_HAMMER_HAIRCUT
RISK_DOWE_TAKER = _vol_risk.RISK_DOWE_TAKER
RISK_HAMMER_TAKER = _vol_risk.RISK_HAMMER_TAKER
RISK = RISK_DOWE_HAIRCUT
WARMUP_DOWE = _vol_risk.WARMUP_DOWE
WARMUP_HAMMER = _vol_risk.WARMUP_HAMMER
WARMUP = _vol_risk.WARMUP
