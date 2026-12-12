"""Winner entry delay (batch 63): latency robustness of the winners.

Shifts the registry winners' (day_of_week_effect + hammer) entry
signals +1/+2/+4 bars later — exits, stops, trails, max-hold and
sizing untouched — and reruns the full book per delay under the
maker-haircut 9bp RT cost model. Gate pre-registered in
CALIBRATION.md: PASS only if +2-bar delay retains >= 50% of
baseline net and stays net-positive. Paper only.
"""

from strategies.winner_entry_delay import delay

__all__ = ["delay"]
