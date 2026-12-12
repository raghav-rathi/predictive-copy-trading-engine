"""Winner bootstrap (batch 63): sampling uncertainty of the winners.

Bootstraps the registry winners' (day_of_week_effect + hammer)
pooled closed trades under maker-haircut 9bp RT costs: iid
resampling (20,000 seeded draws) for expectancy/net percentile
CIs and P(expectancy <= 0), plus a calendar-week block bootstrap
(10,000 draws) as the dependence-robust check. Gate
pre-registered in CALIBRATION.md: PASS only if the 95% iid CI
lower bound for expectancy is > $0. Bootstrap does not fix
selection (batch 62 Bonferroni p = 0.7457). Paper only.
"""

from strategies.winner_bootstrap import bootstrap

__all__ = ["bootstrap"]
