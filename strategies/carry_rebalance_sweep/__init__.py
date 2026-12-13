"""Carry rebalance sweep (batch 64): rotation frequency vs never.

Always-on equal-weight carry basket vs monthly/weekly/daily
rotation into the highest trailing-7d funding coin, 11bp RT on
rotated notional. Gate pre-registered in CALIBRATION.md.
Paper only."""

from strategies.carry_rebalance_sweep import rebalance

__all__ = ["rebalance"]
