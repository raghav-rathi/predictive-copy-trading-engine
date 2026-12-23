# carry_funding_level_correlation (batch 74)

FAIL (gate: mean pairwise hourly Pearson >= 0.30) — carry is
NOT one factor at hourly frequency: mean pairwise Pearson of
funding levels is 0.195 (Spearman 0.242) over 6,808 aligned
hours. BTC-ETH is the coupled pair (Pearson 0.420, Spearman
0.464); HYPE is nearly its own stream vs ETH (0.029 / 0.100)
and weakly coupled to BTC (0.137 / 0.163). Daily-mean
correlations run higher (mean Pearson 0.321 over 283 complete
days; BTC-ETH 0.560) — slow funding regimes co-move more than
hourly levels do. Basket APR 7.34%, net +$1,712 on $30k.

Read: the 3-coin basket does diversify hourly funding income,
mostly via HYPE. That is a statement about level correlation
in this window, not tail safety — joint negative-funding
episodes can still cluster. Funding-income diagnostic only;
spot leg/basis/fees not modelled.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_level_correlation/run_carry_funding_level_correlation.py
python3 -m unittest discover -s strategies/carry_funding_level_correlation -t .
```

Paper only, no network in tests or runner (local CSVs).
