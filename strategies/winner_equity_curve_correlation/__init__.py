"""winner_equity_curve_correlation (batch 71): Rolling 30d daily-PnL correlation stability, dow vs hammer (not cumulative curves).

Paper only. See CALIBRATION.md for the pre-registered gate."""

from strategies.winner_equity_curve_correlation import rolling_corr

__all__ = ["rolling_corr"]
