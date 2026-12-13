"""Winner MFE/MAE (batch 64): excursion anatomy of dow+hammer.

Measures per-trade maximum favourable/adverse excursion on 1h
bars, capture ratio (realised gross / MFE), give-back, and
winner-vs-loser MAE for the pooled registry winners. Gate
pre-registered in CALIBRATION.md. Diagnostic only — one trade
set, never double-counted. Paper only."""

from strategies.winner_mfe_mae import mfe_mae

__all__ = ["mfe_mae"]
