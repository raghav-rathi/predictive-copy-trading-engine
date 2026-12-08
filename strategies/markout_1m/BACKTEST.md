# Markout Persistence on 1m Candles — BACKTEST (live run, 2026-12-08)

Batch 59, ledger experiment #2. First run in which the 60s
markout gate is evaluable at all: two adjacent 36h windows
fitted inside the retained 1m range, signed markouts at 1m /
5m / 10m horizons (60s / 300s / 600s) from the 1m grid itself.

## Retention (verified, not assumed)

Live probe at run start (2026-12-08 14:21 UTC): a 10-day-back
1m request for BTC returned exactly **5,000 bars**, earliest
**2026-12-05T03:02:59Z**, span 83.32h = **3.472 days**,
`cap_hit=True`. A second manual probe 4 minutes earlier gave
earliest 02:58:59Z — the window slides forward with wall
clock, as expected. Batch 57's "~3.5 days" claim is confirmed.

## Windows

| Window | UTC | Length |
|---|---|---|
| W1 | 2026-12-05 12:00 → 2026-12-07 00:00 | 36h |
| W2 | 2026-12-07 00:00 → 2026-12-08 12:00 | 36h |

W1 starts ~9h after the retention floor so every fill's 1m
markout price is covered; W2 ends ~2h before the run so the
10m horizon is covered for the last fills. No candle-fetch
errors on either grid (1m or 5m).

## Universe and fills

55 wallets fetched (15 vaults + top-40 leaderboard by 30d
volume), 0 failed, 0 timed out, 25-min timebox respected for
fill fetching (elapsed 1,515s total; scoring + cache append ran
after the fetch deadline). **329,743 fills** across **180
coins**: W1 108,498, W2 221,245.

W2 has ~2× W1's fills. The extra volume is concentrated in
wallets that were inactive in W1: LB#35 (2,031 → 19,891),
LB#40 (6,063 → 22,623), LB#15 (556 → 5,556), LB#32
(0 → 18,817), beatmaker1@proton.me (0 → 18,126),
LB#14 (0 → 15,241), Oven Knight (0 → 13,920). 18 wallets had
zero fills in both windows (incl. Kairos Fi, Vapor Vault,
69 Jump Street, and LB#1/2/4/5/6/7/8) and 17 traded in exactly
one window — the same single-window-trader pattern batch 58
found, compressed into 36h windows.

## Persistence (gate: Spearman rho > 0.3, n >= 8)

| Horizon | rho | n | Verdict |
|---|---|---|---|
| 60s (1m) | **+0.500** | 17 | **PASS** |
| 300s (5m) | +0.118 | 17 | FAIL |
| 600s (10m) | −0.061 | 17 | FAIL |

Qualifying wallets (≥ 10 fills in each window): 7 vaults
(AIQuantPulse, Black Ops, GeorgV Copytrading, Queen [Bee],
Ultron, pakhom, songer1993.hl) + 10 leaderboard (LB#9, LB#15,
LB#29, LB#31, LB#33, LB#35, LB#36, LB#37, LB#40,
NMTD -Thank you Jeff).

Per-wallet notional-weighted signed markouts (bp):

| Wallet | W1 60s | W2 60s | W1 300s | W2 300s | W1 600s | W2 600s |
|---|---|---|---|---|---|---|
| AIQuantPulse | +4.30 | +0.92 | +11.92 | +4.68 | +13.18 | −2.87 |
| Black Ops | +1.56 | −3.83 | −31.79 | +14.73 | −34.70 | −12.65 |
| GeorgV Copytrading | +2.94 | −1.88 | +19.05 | −1.69 | +26.54 | −8.42 |
| LB#15 0x04889bbf | −22.17 | +4.19 | −57.17 | −2.07 | −45.58 | −33.67 |
| LB#29 0x856c3503 | −3.20 | −4.83 | −2.02 | −3.07 | −1.15 | +0.68 |
| LB#31 0xf71ab4e4 | −1.47 | +0.72 | −0.73 | +2.00 | −4.58 | +2.07 |
| LB#33 0xdcb45a89 | +4.14 | +9.10 | −11.31 | −9.83 | −23.37 | +2.97 |
| LB#35 0xb07856eb | +0.89 | +1.85 | +5.48 | +0.36 | +2.63 | −0.25 |
| LB#36 0x3bcae23e | −1.46 | −2.04 | −1.07 | −0.06 | +5.08 | +9.38 |
| LB#37 0xf58b673c | +0.74 | +0.36 | +2.03 | +1.03 | +2.08 | +1.68 |
| LB#40 0xc179e039 | +0.63 | −0.63 | +12.58 | −0.41 | +14.94 | +3.71 |
| LB#9 0xc926ddba | +6.05 | +1.26 | +3.23 | −1.76 | +4.60 | −3.32 |
| NMTD -Thank you Jeff | −2.96 | −5.14 | +1.08 | +2.75 | +4.15 | +18.73 |
| Queen [Bee] | −7.75 | −8.87 | −1.06 | −6.38 | +24.80 | −5.57 |
| Ultron | −2.94 | −5.04 | −47.68 | −8.10 | −37.12 | −0.67 |
| pakhom | −5.21 | −5.61 | −8.19 | +3.09 | −22.45 | +6.90 |
| songer1993.hl | −3.01 | +0.09 | −35.82 | +33.62 | −37.61 | +109.63 |

## Honest verdict

**Technical PASS at 60s (rho = 0.500, n = 17) — but NOT a
robust persistence signal.** The 300s and 600s horizons fail
on the same wallets in the same windows, and the three
horizons disagree with each other, exactly as in batches 57
(10min 0.309 / 15min 0.261) and 58 (10min 0.321 / 15min 0.086
/ 60min −0.136). The 60s rho is also partly a "worst stay
worst" effect: Queen [Bee] (−7.75 → −8.87), pakhom
(−5.21 → −5.61), Ultron (−2.94 → −5.04) and NMTD
(−2.96 → −5.14) are markout-negative in both windows, which
ranks them consistently without any wallet being
markout-positive in both windows at a meaningful size
(LB#33 +4.14 → +9.10 and LB#37 +0.74 → +0.36 are the only
two positive in both; LB#35 +0.89 → +1.85 is the third).

Do NOT advance to slow-copy on this evidence alone. What
would change the verdict: the same 60s gate passing on a
second, non-overlapping window pair (the 1m cache this batch
seeds makes that possible once ~7+ days accumulate), and the
300s/600s horizons agreeing with the 60s ranking instead of
contradicting it.

## Proxy validation: 5m grid vs true 1m grid at 600s

| Scope | Wallet-level rho | n wallets | Fill-level rho | n fills |
|---|---|---|---|---|
| Combined W1+W2 | **0.928** | 37 | **0.850** | 329,743 |
| W1 | 0.951 | 26 | 0.836 | 108,498 |
| W2 | 0.863 | 31 | 0.862 | 221,245 |

The measurement device is sound: the 5m-candle proxy
preserves the 1m-grid ranking (wallet rho 0.86–0.95) and the
individual markouts (fill rho 0.84–0.86). The weak persistence
at 300s/600s is in the wallets, not the grid. This also
retro-validates batches 57–58's 5m-derived numbers.

## 1m candle cache (seeded by this run)

`data/candles_1m/` (git-ignored): BTC / ETH / HYPE, 4,998 bars
each, contiguous (0 gaps), 2026-12-05T03:27:59Z →
2026-12-08T14:44:59Z (83.3h). 5,000 bars fetched per coin;
the two most recent bars were still-open minutes at fetch
time and are excluded by design. Daily `collect_1m.py` runs
extend this by ~1,440 bars/day per coin; after ~4 more days
the cache holds a full 7-day 1m history and the gate can be
re-run on a second, non-overlapping window pair.

## Full numbers

Machine-readable: `results.json` (per-wallet scores for both
windows, Spearman details, proxy validation, retention probe,
cache stats). Unit tests: 23/23 green
(`python3 -m unittest discover -s strategies/markout_1m -t .`).
