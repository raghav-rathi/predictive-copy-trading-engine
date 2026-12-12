# winner_bootstrap (batch 63)

Sampling-uncertainty audit of the registry winners
(`day_of_week_effect` + `hammer`): how wide is the confidence
interval around the pooled ~$31/trade expectancy, and how often
would a resampled book of the same size lose money?

- **iid bootstrap** — pooled closed trades (maker-haircut 9bp
  RT) resampled with replacement, 20,000 seeded draws;
  percentile CIs for expectancy and net, P(expectancy ≤ 0),
  pooled + per underlying.
- **Block bootstrap** — whole UTC calendar weeks of entry
  resampled with replacement, 10,000 seeded draws; preserves
  within-week dependence across coins/underlyings that iid
  resampling assumes away.

Gate pre-registered in `CALIBRATION.md`: PASS only if the lower
bound of the 95% iid CI for pooled expectancy is > $0.
**Result: PASS** — CI95 [$12.76, $49.85], P(expectancy ≤ 0) =
0.0004; the week-block CI [$6.73, $54.93] agrees in sign with
the expected wider width. **Bootstrap does not fix selection**
(batch 62 Bonferroni p = 0.7457): this says the in-sample edge
is not a few lucky trades, not that it is real OOS. Details in
`BACKTEST.md` / `results.json`.

Window: t in [1773525600000, 1797084000000) (2026-03-14 22:00 UTC
→ 2026-12-12 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE,
$10k/coin per underlying, funding off, paper only.

Run: `python3 strategies/winner_bootstrap/run_winner_bootstrap.py`
Tests: `python3 -m unittest strategies.winner_bootstrap.test_winner_bootstrap`
