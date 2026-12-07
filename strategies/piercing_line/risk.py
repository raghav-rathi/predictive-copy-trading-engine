"""Piercing line risk config.

One fixed configuration, chosen from the brief before
any backtest, not tuned to PnL: 1.5xATR hard stop below
the entry, no trailing stop, no take-profit target,
24-bar max hold (a reversal is given ~1 day to play
out; the hold is a backstop, not the exit), 1% risk per
trade, 3x leverage cap. Long-only.
"""

from strategies.base import RiskConfig

RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=1.5,
    trail_atr_mult=None,
    target_atr_mult=None,
    max_hold_bars=24,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00045,
    slippage_rate=0.0001,
    allow_longs=True,
    allow_shorts=False,
)

WARMUP = 60
