"""Double top risk config.

House standard: 2xATR hard stop, 3xATR chandelier trail,
no ATR take-profit target (the pattern-height target is
a signal exit in signals.py), 120-bar max hold, 1% risk
per trade, 3x leverage cap. Short only.

Deviation note: the brief says "stop above second top".
The house hard stop is 2xATR from entry; the pattern
invalidation (close above the second top) is enforced
as a signal exit instead, because the harness stop is
ATR-based, not level-based. On these patterns the entry
is below the neckline, so 2xATR from entry is usually
at or above the second top anyway.
"""

from strategies.base import RiskConfig

RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=2.0,
    trail_atr_mult=3.0,
    target_atr_mult=None,
    max_hold_bars=120,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00045,
    slippage_rate=0.0001,
    allow_longs=False,
    allow_shorts=True,
)

WARMUP = 60
