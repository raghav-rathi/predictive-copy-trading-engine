"""Maker fill simulation (batch 64): ALO fill realism for winners.

Replays the pooled day_of_week_effect + hammer book and asks whether
its entries could actually have been filled post-only (ALO) at the
signal-bar close within K=4 bars, trading strictly through the limit.
Gate pre-registered in CALIBRATION.md. Diagnostic only — the filled
book is a subset of the baseline trades, never double-counted.
Paper only."""

from strategies.maker_fill_simulation import maker_fill

__all__ = ["maker_fill"]
