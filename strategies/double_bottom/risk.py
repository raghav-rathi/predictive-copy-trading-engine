"""Double Bottom risk config.

The pattern stop is the second-bottom low and the target
is neckline + pattern height, both implemented as signal
exits in signals.py (close-based). The harness 4xATR hard
stop is sized to the median pattern height on this window
(~3.9x ATR, see CALIBRATION.md): it acts as a catastrophic
backstop just beyond the typical pattern stop rather than
cutting trades at the house 2xATR, which would sit well
inside the pattern. 3xATR chandelier trail, 240-bar max
hold (a W-pattern breakout is given ~10 days to reach its
projection), 1% risk/trade, 3x leverage cap. Long only.
"""

from strategies.base import RiskConfig

RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=4.0,
    trail_atr_mult=3.0,
    target_atr_mult=None,
    max_hold_bars=240,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00045,
    slippage_rate=0.0001,
    allow_longs=True,
    allow_shorts=False,
)

WARMUP = 60
