"""Winner streak runs (batch 64): serial independence of winners.

Orders the pooled day_of_week_effect + hammer closed trades by exit
time and tests whether win/loss outcomes are serially independent
(runs test, lag-1 autocorrelation, streak lengths vs permutation).
Gate pre-registered in CALIBRATION.md. Diagnostic only — one trade
set, never double-counted. Paper only."""

from strategies.winner_streak_runs import streak_runs

__all__ = ["streak_runs"]
