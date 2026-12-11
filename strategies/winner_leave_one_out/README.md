# winner_leave_one_out (batch 62)

Concentration audit, not a strategy. Batch 61's placebo left the
registry winners (`day_of_week_effect` + `hammer`) standing
within-sample; this unit asks the next falsification question: is
the combined net broad-based, or is it one coin / one weekday / one
month / a handful of trades wearing a trench coat?

- **Leave-one-out** — combined net with each coin, each entry
  weekday (UTC), and each entry month (UTC) removed in turn.
- **Top-k share** — how much of combined net the top-5 and top-10
  trades carry.
- **Contribution tables** — per-coin and per-weekday (and
  per-month / per-underlying in `results.json`) trades, net, share
  of net, PF, expectancy.

All slices re-cut the SAME pooled closed trades (maker-haircut
9bp RT). They overlap, are not additive, and are never
double-counted as separate books. Exclusions are arithmetic on
closed trades, not backtest reruns: removing a weekday does not
admit replacement trades or re-size survivors. (For coins the
arithmetic equals the rerun — each (underlying, coin) book is an
independent $10k account.)

Gate pre-registered in `CALIBRATION.md`: PASS only if no single
exclusion flips combined net negative AND top-10 trades < 50% of
combined net. Results in `BACKTEST.md` / `results.json`. The
selection-bias caveat from batch 61 applies unchanged: these
winners were picked from ~670 strategies, so breadth here is
necessary, not sufficient.

Window: t in [1773525600000, 1796997600000) (2026-03-14 22:00 UTC →
2026-12-11 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin
per underlying, funding off, paper only.

Run: `python3 strategies/winner_leave_one_out/run_winner_leave_one_out.py`
Tests: `python3 -m unittest discover -s strategies/winner_leave_one_out -t .`
