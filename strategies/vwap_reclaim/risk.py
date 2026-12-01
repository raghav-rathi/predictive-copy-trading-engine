"""VWAP reclaim risk config.

House standard: 2xATR hard stop, 3xATR chandelier trail,
3xATR take-profit target (the brief's "ATR stop/target":
1.5R vs the 2xATR stop), 120-bar max hold (~5 days; a
reclaim is given time to run, the hold is a backstop,
not the exit), 1% risk/trade, 3x leverage cap.
Two-sided.
"""

from strategies.base import RiskConfig

RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=2.0,
    trail_atr_mult=3.0,
    target_atr_mult=3.0,
    max_hold_bars=120,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00045,
    slippage_rate=0.0001,
    allow_longs=True,
    allow_shorts=True,
)

WARMUP = 60
