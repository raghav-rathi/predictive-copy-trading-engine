# Batch 76 plan — 2026-12-25

Volume: orchestrator `pick_volume` on recent counts [68, 47, 30]
(batch 73/74/75) returns 80 — the first total in [25, 90] at least
12 away from each of the last three days. Twelve units (the cap),
six granular commits each, plus cache/aggregate/summary/ledger
commits land on 80 organically; no filler.

Direction, per the AGENTS.md ledger (2026-12-06 research review is
binding): no new 1h indicator churn. The open questions are
(1) whether the dow+hammer winner book is one concentrated bet or
a broad edge, (2) whether forward OOS (cum -$1,077.55 at n=15,
PF 0.22 after batch 75) can still recover and what n actually
falsifies it, and (3) whether the always-on funding carry basket
(~7.3% APR funding-income) has timing/diversification structure
worth harvesting. Batch 76 attacks exactly those:

- `forward_paper_v18` — OOS day 18, strict trade-through, seeded
  read-only from v17.
- `winner_forward_power` — bootstrap recovery probabilities by
  n=20/30/50 from the in-sample trade distribution; is the
  proposed n=20 falsification point decisive?
- `winner_thursday_dependence` — dow was ~75% Thursday in batch
  49, 84.7% in batch 64; leave-Thursday-out book.
- `winner_fee_tier_sensitivity` — net vs round-trip cost tier
  3-30bp; breakeven bp (batch 63: 47.47bp).
- `winner_rolling_sharpe_stability` — rolling 60d/90d daily
  Sharpe sign stability.
- `winner_tail_dependence_coins` — joint worst-decile days across
  BTC/ETH/HYPE vs independence: one bet or three?
- `winner_intramonth_profile` — week-of-month concentration.
- `winner_trade_spacing` — entry inter-arrival CV vs Poisson:
  how many independent bets is 364 trades?
- `carry_funding_volatility_regime` — trailing funding-vol
  quintile vs forward APR (causal).
- `carry_funding_extreme_events` — post-extreme funding
  persistence at basket level.
- `carry_funding_beta_market` — daily funding income vs BTC
  returns: does carry dry up on down-days?
- `carry_funding_weekday_profile` — funding APR by UTC weekday.

All gates pre-registered in each unit's CALIBRATION.md before
running. Window t in [1773525600000, 1798207200000), Hyperliquid
1h BTC/ETH/HYPE, maker-haircut 9bp RT primary, taker 11bp
sensitivity, funding off for the winner book. Diagnostics on the
same pooled book are never double-counted; the counted print is
the book once (scripts/aggregate_batch76.py). Paper only.
