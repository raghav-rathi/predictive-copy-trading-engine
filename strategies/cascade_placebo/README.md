# cascade_placebo (batch 61)

Falsification unit, not a strategy. Batch 60's `cascade_filter_v2`
dir3 rule beat no-filter by ~$108 and blanket6 by ~$47 combined —
noise-sized margins. This unit asks whether vetoing the *specific*
entries dir3 vetoes beats vetoing the *same number* of randomly
chosen entries:

- **Random-veto placebo** — 200 seeded draws; each draw vetoes
  exactly as many raw entries as dir3 does, matched per underlying,
  per coin, and per side, chosen at random; full backtest rerun
  per draw (knock-on effects included). Same again at blanket6's
  larger veto count, for context (count-matched, not
  window-shaped — see CALIBRATION.md).

Gate pre-registered in `CALIBRATION.md`: PASS only if dir3's
combined net improvement over no-filter exceeds the 95th
percentile of the random-veto improvement distribution
(maker-haircut 9bp RT). Results in `BACKTEST.md` / `results.json`.

Window: t in [1773525600000, 1796911200000) (2026-03-14 22:00 UTC →
2026-12-10 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin
per underlying, funding off, paper only. Cascade definition and
dir3/blanket6 rules imported unchanged from `cascade_filter_v2`.

Run: `python3 strategies/cascade_placebo/run_cascade_placebo.py`
Tests: `python3 -m unittest discover -s strategies/cascade_placebo -t .`
