# winner_coin_drawdown — backtest (batch 71)

Window t in [1773525600000, 1797775200000); bars BTC/ETH 6736,
HYPE 6734. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(Dec 19->20 extension closed no new trades — identical print
to batch 70; re-run of registry winners, NOT new alpha.)

Haircut realised-equity drawdown (exit events):
- POOLED: maxDD $2,057.28 (3.43% of $60k, 0.20x net), recovery
  4.92, underwater 84.9% of exits, longest underwater 51.4d.
- BTC: 116t, net $1,766.57, maxDD $1,480.88 (7.40% of $20k
  coin capital, 0.84x net), recovery 1.19, underwater 89.7%
  of exits, longest 217.0d. Peak $1,994.32 on 2026-05-08,
  trough $513.44 on 2026-09-03, ends $1,766.57 — the maxDD
  episode is STILL unrecovered at window end. PF 1.29.
- ETH: 120t, net $6,210.79 (61% of pooled net), maxDD $954.90
  (4.77% cap, 0.15x net), recovery 6.50, underwater 75.0%,
  longest 70.0d, PF 2.08.
- HYPE: 122t, net $2,136.12, maxDD $668.78 (3.34% cap, 0.31x
  net), recovery 3.19, underwater 86.9%, longest 45.0d, PF 1.35.
Taker: BTC maxDD $1,590.84 = 1.05x its $1,516.64 net, recovery
0.95; ETH 0.16x, HYPE 0.34x; pooled $2,108.20 (0.22x).

Verdict: **FAIL** — BTC breaks the pre-registered 0.50x
maxDD/net gate at 0.84x (taker 1.05x); ETH/HYPE pass easily.
Honest read: pooled DD flatters the book — this is an ETH book
(61% of net, recovery 6.5) subsidising a BTC book that spent
217 days underwater and never regained its May peak. Equal
$10k-per-book sizing over-allocates BTC relative to its
realised path; any sizing change is still in-sample fitting
until forward paper says otherwise. Realised DD understates
intra-trade MTM DD.
