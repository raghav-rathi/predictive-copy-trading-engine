"""Winner tail risk (batch 64): tail anatomy of pooled dow+hammer.

Worst-10 share, CVaR95/99 per trade, max single-day loss,
skew/kurtosis, downside deviation/Sortino, gain-to-pain. Gate
pre-registered in CALIBRATION.md. Diagnostic only, paper only."""

from strategies.winner_tail_risk import tail_risk

__all__ = ["tail_risk"]
