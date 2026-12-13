"""Dow weekday profile (batch 64): is day_of_week_effect just Thursday?

Partitions dow's closed trades by entry weekday (UTC), plus
ex-Thursday / Thursday-only books and Thursday's share of dow
net; hammer per-weekday is the control. Gate pre-registered
in CALIBRATION.md. Diagnostic only — subsets of one trade
set, never double-counted. Paper only."""

from strategies.dow_weekday_profile import weekday_profile

__all__ = ["weekday_profile"]
