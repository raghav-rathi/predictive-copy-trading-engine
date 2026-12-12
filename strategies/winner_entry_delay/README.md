# winner_entry_delay (batch 63)

Latency-robustness audit of the registry winners
(`day_of_week_effect` + `hammer`): does the edge survive acting
late, or is it a precise-timing artifact of entering at the open
right after the signal bar?

- **Manipulation** — entry signals (`long_entry`/`short_entry`)
  shifted +1, +2, +4 bars later; exit signals, stops, trails,
  max-hold and sizing untouched, so holds shorten against the
  original exit schedule (a signal-exit that fires before the
  delayed entry is missed and the position rides to
  stop/target/max-hold — the honest follower experience).
- **Books** — full backtest rerun per delay (occupancy/sizing
  re-compound), maker-haircut 9bp RT primary, taker 11bp RT
  sensitivity, combined + per underlying, with net/expectancy/
  trade retention vs the 0-delay baseline.

Gate pre-registered in `CALIBRATION.md`: PASS only if the +2-bar
delay retains ≥ 50% of baseline net AND stays net-positive
(haircut). **Result: PASS** — +2 bars retains 78.0% of net
($8,469.62 of $10,853.60); even +4 bars retains 65.3%. The edge
decays with lag but is not a one-bar timing artifact. Selection
caveat stands (batch 62 Bonferroni p = 0.7457): this is
in-sample robustness, not OOS evidence. Details in
`BACKTEST.md` / `results.json`.

Window: t in [1773525600000, 1797084000000) (2026-03-14 22:00 UTC
→ 2026-12-12 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE,
$10k/coin per underlying, funding off, paper only.

Run: `python3 strategies/winner_entry_delay/run_winner_entry_delay.py`
Tests: `python3 -m unittest strategies.winner_entry_delay.test_winner_entry_delay`
