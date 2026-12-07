# Markout Universe — Backtest (live run, 2026-12-07)

Ledger experiment #2, batch 58. Batch 57's `markout_scorer` was
INCONCLUSIVE on 15 vaults (n=10 qualifying, 10min rho=0.309
marginal pass, 15min rho=0.261 fail, 60s unevaluable). This unit
expands the universe to all 15 public vault leaders PLUS the top
80 leaderboard wallets by 30-day volume and re-tests persistence
over two adjacent 10-day windows shifted one day forward
(W1 2026-11-17 -> 2026-11-27, W2 2026-11-27 -> 2026-12-07, both
ending 14:00 UTC). Horizons 10min / 15min / 60min, all from paged
5m candles. Full machine-readable output: `results.json`.

## Universe and fetch (what was actually attempted)

| | |
|---|---|
| Universe | 95 wallets: 15 vaults + 80 leaderboard (top by 30-day volume) |
| Attempted | 56 / 95 — the 25-minute live-fetch timebox expired at LB#41 |
| Not attempted (timebox) | 39 (LB#42–LB#80, incl. `2 freres 2 fauves`, `Auros`, `Greg`, `ptas2`, `thank you JEFF`) |
| Failed fetches | 0 |
| Timed out mid-wallet (partial fills kept) | 1: LB#41 0xec4a6f59 (4,281 fills recovered) |
| Truncated wallets (chunk budget hit) | 8: LB#11, LB#15, LB#23, LB#30, LB#31, LB#36, LB#39, NMTD |
| Total fills recovered | **506,559** (W1 126,621 / W2 379,938) across **236 coins** |
| Run elapsed | 2,664.5 s (~44 min: 25 min fetch + ~19 min scoring/validation) |

### Why the qualifying set only grew 10 -> 15

The expanded universe did NOT deliver >= 50 qualifying wallets.
Of the 56 attempted:

- **11 wallets have 0 fills in both windows** (Kairos Fi, Vapor
  Vault, LB#1, LB#5, LB#7, LB#8, LB#18, LB#19, LB#20, LB#28,
  LB#40) — including LB#1, the top wallet by 30-day volume
  ($57.6B). Volume ranking is a noisy selector: top-volume rows
  include spot-only / vault-contract / inactive addresses.
- **28 wallets have fills in exactly one window.** Direct probe
  confirmed LB#2 (0xf5d81a13) and LB#3 (0x399965e1) genuinely
  return 0 fills for W1 via `userFillsByTime` — these are
  single-window traders (new/rotated HFT wallets whose activity is
  concentrated in one 10-day window), not a fetch bug.
- **4 of the 8 truncated wallets lost a whole window to the chunk
  budget**: LB#11, LB#15, LB#23, LB#31 recovered 20k–31k fills in
  W1 and 0 in W2. Direct probe confirmed rank-11's W2 query
  returns fills, so those W2 zeros are a fetch artifact: the
  64-chunk budget is shared across both windows and W1's
  depth-first subdivision starves W2 (see CALIBRATION.md). The
  other 4 truncated wallets (LB#30, LB#36, LB#39, NMTD) had
  genuine W1=0 and partial W2 recovery.

Net: **15 wallets qualify** (>= 10 fills in EACH window with a
computable markout at the horizon) — 11 vaults + 4 leaderboard
(LB#4, LB#6, LB#25, LB#29). The target of >= 50 was not reached;
the binding constraints are (a) single-window activity among
leaderboard wallets and (b) the fetch timebox + chunk budget.

## Persistence (Spearman rho of wallet markout rankings, W1 vs W2)

| Horizon | rho | n | Verdict (rho > 0.3, n >= 8) |
|---|---|---|---|
| 10min (600s) | **+0.321** | 15 | PASS (marginal — 0.021 above the gate) |
| 15min (900s) | **+0.086** | 15 | FAIL |
| 60min (3600s) | **-0.136** | 15 | FAIL |

The 60s gate itself remains **UNEVALUABLE**: 1m candles reach
back only to ~2026-12-04, so W1 has zero 60s coverage. No 10s
number is reported (public REST cannot resolve 10s).

### Qualifying wallets (10min markout, bp, W1 -> W2)

| Wallet | 10m W1 | 10m W2 | 15m W1 | 15m W2 | 60m W1 | 60m W2 | Fills W1/W2 | Net PnL W1/W2 ($) | Max DD W1/W2 ($) |
|---|---|---|---|---|---|---|---|---|---|
| AIQuantPulse | +5.32 | +11.53 | +7.82 | +9.47 | +17.10 | +16.71 | 3196/3044 | -41,713/+30,434 | 79,986/8,534 |
| Aaroh | +4.50 | +4.65 | +1.24 | +3.29 | +10.68 | +34.10 | 99/47 | -4,055/+643 | 4,055/65 |
| Apex Strategy | +5.20 | +23.51 | +14.51 | -25.71 | -15.17 | -7.71 | 154/218 | -477/-5,450 | 1,192/5,470 |
| Black Ops | -2.29 | -21.72 | -8.64 | -32.65 | -22.82 | -8.01 | 118/204 | -93,257/-395,565 | 93,257/395,565 |
| GeorgV Copytrading | +11.17 | +9.44 | -25.67 | +1.33 | -43.82 | +25.73 | 141/383 | -4,115/+14,346 | 4,234/4,483 |
| LB#25 0x933ad14e | +5.05 | +17.59 | -19.13 | +20.16 | -8.59 | -8.44 | 40/1893 | -8/-3 | 13/3 |
| LB#29 0x856c3503 | +0.64 | -15.88 | +10.45 | -15.18 | -22.86 | -31.23 | 2835/2366 | +65,617/+21,361 | 12/476 |
| LB#4 0x7839e2f2 | -26.19 | +134.22 | -30.35 | +220.64 | -45.81 | +75.91 | 52/47 | +60/-1 | 0/1 |
| LB#6 0x87f9cd15 | +1.44 | +10.84 | +1.69 | +12.95 | +8.54 | +1.45 | 142/481 | +518/+6,402 | 126/582 |
| Queen [Bee] | +8.96 | +5.27 | +12.73 | +3.83 | +6.29 | -47.77 | 725/1118 | +1/+125 | 99/199 |
| Ultron | +0.85 | -13.12 | -5.75 | -14.26 | -15.63 | +2.44 | 53/131 | -75,503/-292,404 | 75,503/292,404 |
| V3 momentum | +7.30 | +31.83 | -20.37 | -30.15 | -14.73 | -70.12 | 316/58 | -1,846/+1,387 | 2,249/6 |
| pakhom | -0.93 | -36.12 | +0.22 | -16.79 | +1.09 | -44.73 | 3022/1215 | -8,543/-3,406 | 8,548/3,499 |
| songer1993.hl | +10.05 | -1.68 | +18.44 | -3.57 | +11.32 | -3.55 | 1730/814 | +173/+981 | 118/221 |
| winning-fortunes | -7.31 | -9.44 | -31.49 | -42.56 | -94.51 | +4.30 | 98/169 | -242/-9,535 | 497/9,764 |

Notes:

- LB#4's W2 markouts (+134bp 10min, +221bp 15min) are extreme
  on 47 fills with ~$0 net PnL — a dust-notional wallet whose
  ranking swings dominate the small-n Spearman. The 10min rho
  0.321 is not robust to that one wallet.
- Sign flips are common: Apex, GeorgV, LB#29, V3, pakhom,
  songer1993.hl and Queen [Bee] all flip sign at one or more
  horizons between windows. A persistent skill signal would not
  flip this often.
- Markout and net PnL disagree often (Black Ops and Ultron are
  deeply PnL-negative in both windows while their markouts
  wander; LB#29 is the most PnL-positive qualifier while its
  markouts go negative in W2). This is the same pattern batch 57
  found: markout-positive does not imply PnL-positive.

## Proxy validation: 5m-grid vs 1m-grid markouts (W2 overlap)

Same fills scored under both candle grids; agreement over the
overlap where 1m candles exist (~Dec 4 05:06 UTC -> Dec 7 14:00).

| Horizon | Wallet-level Spearman | n wallets | Fill-level Spearman | n fills |
|---|---|---|---|---|
| 10min | **0.771** | 38 | **0.853** | 340,292 |
| 15min | **0.965** | 38 | **0.904** | 340,295 |
| 60min | **0.980** | 38 | **0.976** | 340,331 |

The 5m grid preserves the 1m grid's wallet ranking well and
increasingly so at longer horizons — the proxy is validated as a
measurement device. But individual-wallet values can disagree
sharply (e.g. Apex Strategy 10min: +90.15bp under 5m vs -43.21bp
under 1m on the overlap), so the 5m grid is a good *ranking*
proxy, not a precise per-wallet estimator at 10min.

## Verdict

**Technical PASS at 10min (rho=0.321, n=15), FAIL at 15min and
60min — no robust persistence.** The expanded universe moved the
10min rho from 0.309 (batch 57, n=10) to 0.321 (n=15) and the
15min rho from 0.261 down to 0.086; the 60min rho is negative.
The three horizons disagree with each other, sign flips are
common, and the qualifying set is still only 15 wallets because
leaderboard wallets are mostly single-window traders. This is the
same conclusion as batch 57 on a bigger sample: **do not advance
to slow-copy on this evidence.** The copy thesis stays on
probation; the next step for experiment #2 is fixing the fetch
(per-window chunk budgets, activity-prefiltered universe) and
re-testing, not building the copy book.

## Cost model

No cost model applies to the persistence test itself (markouts
are gross price moves, not traded PnL). Net PnL per wallet is
Σ(closedPnl − fee) straight from Hyperliquid fill fields; no
funding modelled; max drawdown is fills-only (open positions not
marked to market — a lower bound). See CALIBRATION.md.
