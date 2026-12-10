# Carry frontier — Backtest (batch 61, real cache numbers)

Window t in [1773525600000, 1796911200000) — 2026-03-14T22:00Z →
2026-12-10T14:00Z excl., 6,496h. Funding: `data/funding/{BTC,ETH,HYPE}_1h.csv`.
Eligible (trailing 720h available): 5,798h from 2026-04-13T00:00Z.
$10k notional, 11bp RT per deployment episode. Full 54-cell grid
in `results.json`; non-zero cells below (all other cells deploy
0h / $0).

| Coin | thr | pos> | dep days | eps | gross $ | net $ | dep APR% | total APR% | gate |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 5% | 0.50 | 179.7 | 1 | 396.18 | 385.18 | 7.83 | 5.19 | PASS |
| BTC | 5% | 0.65 | 179.7 | 1 | 396.18 | 385.18 | 7.83 | 5.19 | PASS |
| BTC | 5% | 0.80 | 178.5 | 2 | 394.81 | 372.81 | 7.63 | 5.03 | PASS |
| ETH | 5% | 0.50 | 173.0 | 2 | 356.36 | 334.36 | 7.05 | 4.51 | PASS |
| ETH | 5% | 0.65 | 173.0 | 2 | 356.36 | 334.36 | 7.05 | 4.51 | PASS |
| ETH | 5% | 0.80 | 162.6 | 3 | 340.37 | 307.37 | 6.90 | 4.14 | — |
| ETH | 10% | 0.50/0.65/0.80 | 13.8 | 1 | 39.58 | 28.58 | 7.59 | 0.39 | — |
| HYPE | 5% | 0.50 | 241.6 | 1 | 654.12 | 643.12 | 9.72 | 8.67 | PASS |
| HYPE | 5% | 0.65 | 241.6 | 1 | 654.12 | 643.12 | 9.72 | 8.67 | PASS |
| HYPE | 5% | 0.80 | 231.9 | 2 | 631.69 | 609.69 | 9.60 | 8.22 | PASS |
| HYPE | 10% | 0.50/0.65/0.80 | 111.8 | 7 | 323.06 | 246.06 | 8.04 | 3.32 | — |

Zero deployment everywhere else: BTC >= 10%, ETH/HYPE >= 15%
(all positivity legs). Max trailing-30d mean funding: BTC 9.80%,
ETH 10.19%, HYPE 14.26% APR-equiv. Window mean funding APR:
BTC 6.13%, ETH 6.10%, HYPE 9.76%; positive-hour share
0.819 / 0.823 / 0.902.

Always-on benchmark (eligible hours, 1 episode): BTC net $433.58
(5.85% total APR), ETH $416.44 (5.62%), HYPE $643.12 (8.67%) —
beats or ties every triggered cell. The trigger subtracted value
in-sample; it did not add any.

## Verdict

Gate **PASS** on its letter (8 cells), **only at thr=5%**, which
is near-always-on (deployed 67–100% of eligible hours) — flagging
in-sample selection explicitly: this scan falsifies selective
triggers (>= 10% never clears; >= 15% never even deploys) rather
than discovering a 5% trigger. ETH's pass is 4.51% vs a 4.5% bar.
All APRs are upper bounds (basis risk, margin capital, maker
non-fill unmodelled — see CALIBRATION.md). Carry income in this
regime is real but it is the always-on structural payment
(~4.5–8.7% total-capital APR upper bound), not a timing edge.
