"""Winner exit ablation (batch 63): which exit carries the edge?

Ablates hard stop / chandelier trail / ATR target / all risk exits
one at a time from the registry winners (day_of_week_effect +
hammer) under maker-haircut 9bp RT costs, sizing held identical
when the stop is removed. Gate pre-registered in CALIBRATION.md.
Paper only.
"""

from strategies.winner_exit_ablation import ablation

__all__ = ["ablation"]
