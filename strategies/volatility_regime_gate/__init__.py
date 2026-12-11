"""Volatility regime gate (batch 62): low-vol gating of the winners.

Splits the registry winners' (day_of_week_effect + hammer) entries
by ATR%(14) regime vs its per-coin expanding median (causal, no
lookahead), then reruns the book with high-vol entries gated out.
Gate pre-registered in CALIBRATION.md; reported two-sided if
high-vol entries turn out better. Paper only.
"""

from strategies.volatility_regime_gate import regime

__all__ = ["regime"]
