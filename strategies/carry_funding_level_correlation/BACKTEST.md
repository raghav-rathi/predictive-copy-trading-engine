# carry_funding_level_correlation — backtest (batch 74)

Window t in [1773525600000, 1798034400000), 6,808 aligned
hours, 283 complete UTC days. Always-on short perp + long
spot, $10k/coin; basket APR 7.34%, net +$1,712 on $30k.

Hourly funding-level correlations (Pearson / Spearman):
BTC-ETH 0.420 / 0.464, BTC-HYPE 0.137 / 0.163, ETH-HYPE
0.029 / 0.100. Mean pairwise Pearson 0.195 (gate >= 0.30),
mean Spearman 0.242.

Daily-mean funding correlations (283 complete days): BTC-ETH
0.560 / 0.596, BTC-HYPE 0.268 / 0.266, ETH-HYPE 0.136 /
0.140; mean Pearson 0.321. Averaging to daily means lifts
every pair — the common component is slow regime drift, not
hour-to-hour level lockstep.

Per coin: BTC APR 6.18%, net +$480, hourly std 8.02e-06,
82.0% positive hours. ETH 6.16%, +$479, 8.77e-06, 82.7%.
HYPE 9.69%, +$753, 1.34e-05, 90.2% — highest carry, highest
level volatility, and the diversifier: its level is nearly
uncorrelated with ETH's hourly.

Verdict: **FAIL** — mean hourly Pearson 0.195 < 0.30, so by
the pre-registered gate carry is not single-factor; the
basket genuinely diversifies hourly funding income, driven
by HYPE's independence. Caveats: daily-mean correlation
(0.321) would clear the same bar, so at regime horizons the
streams do co-move; full-sample Pearson understates joint
tail episodes; funding-income only, spot leg/basis/fees/
margin not modelled; one regime, in-sample.
