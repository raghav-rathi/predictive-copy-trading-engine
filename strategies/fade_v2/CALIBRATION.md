# fade_v2 — Calibration

Every threshold, its value, and why. No parameter was tuned to PnL:
the numbers below were fixed from the task spec, the repo ledger, and
the data constraints before the run. Two things changed mid-run on
evidence, and both are recorded as such below rather than hidden:
the fill-sign convention (corrected after the `startPosition`
replay proved the batch-57 convention backwards) and the book's
partial-close position tracking (fixed after the mismatch counter
exposed it). Neither change was tuned to the book's PnL — the sign
fix was forced by the position arithmetic, and the tracking fix left
the book economics byte-identical (verified: 1,943 trades and
+$2,727.13 before and after).

## Screening window

| Parameter | Value | Why |
|---|---|---|
| Screening window (PnL) | 2026-09-08 14:00 → 2026-12-07 14:00 UTC (90 days) | Task spec. Long enough for ≥50 trades per wallet and a stable PnL; short enough that the wallet set is the current universe. |
| Markout window | 2026-11-20 03:05 → 2026-12-07 14:00 UTC (~17.6 days) | **Forced deviation.** 5m candles are capped at the most recent 5,000 bars (verified 2026-12-07: earliest 5m bar 2026-11-20 03:05–05:25 by coin; a Sep-2026 request returns []). Gate (a) is therefore a ~2.5-week markout, gate (b) a 90-day PnL. A 1m/5m archive (or live collection) is the fix. |
| Simulation window | 2026-11-17 14:00 → 2026-12-07 14:00 UTC (20 days) | Task spec. Subset of the screening window — see the in-sample caveat in BACKTEST.md; screen on the pre-window in a rerun. |
| Wallet universe | 15 vaults from `paper_targets.json` + 40 worst-30d-PnL leaderboard wallets | Task spec (expanded universe, target ≥ 50 screened; 55 screened). Leaderboard used for discovery only — see below. |

## Leaderboard discovery

| Parameter | Value | Why |
|---|---|---|
| Source | `https://stats-data.hyperliquid.xyz/Mainnet/leaderboard` (static JSON, 47,514 rows at run time) | There is NO `{"type": "leaderboard"}` info-API endpoint — posting that returns HTTP 422. The app's leaderboard is a public static dump; each row has `ethAddress`, `accountValue`, `displayName`, `windowPerformances` (pnl/roi/vlm per day/week/month/allTime, values as strings). |
| Selection | Worst 40 by **month PnL**, month volume $50k–$20M, account value ≥ $100, excluding the 15 vaults | Worst-month-PnL is the discovery ranking for fade candidates (gate B is about losing money). The volume band keeps the fill fetch feasible: uncapped, the worst losers run $100M–$1.8B/month volume and would need hundreds of thousands of fills each. The band's worst month PnL was −$8,266,123, the 40th −$1,276,507. |
| What it is NOT | Not a ranking, not a gate | Leaderboard PnL is not perp-only and rewards leverage/luck (ledger failure taxonomy). The dual gate is computed from fills only; the leaderboard number never enters a verdict. |

## Dual gate

| Parameter | Value | Why |
|---|---|---|
| Gate (a): markout decile | bottom decile (10th percentile, linear interpolation) of the scored universe | Task spec. Mirrors Zhai's toxic top tail: the edge, if any, lives in the tail, not the median. With 35 scored wallets this admits 4 wallets. Thresholds: 10min −0.006666, 15min −0.008106. |
| Gate (a): markout horizon | **10min primary, 15min robustness**, from 5m candles | Task spec. 5m quantisation: price(t+h) is the open of the first 5m bar at/after t+h, so 10min means a 10–15min horizon (mean ~12.5min) and 15min means 15–20min (mean ~17.5min). NO 1h-bar-close proxy anywhere in this unit (batch 57's proxy failed validation, ρ = −0.15). |
| Gate (a): validation | 5m-derived vs 1m-derived markouts, same horizons, Dec 4–7 overlap | Spearman ρ = **0.92 (10min), 0.95 (15min)** over 23 wallets — the 5m markouts VALIDATE (see BACKTEST.md). |
| Gate (a): min scored fills | 10 | A markout from fewer fills is noise. Minimum observed in-run was 21 (69 Jump Street). |
| Gate (b): net PnL | Σ closedPnl − Σ fees < 0 over 90 days | Task spec. Realised-only: open positions' unrealised PnL is excluded because it is not booked. |
| Trade-count floor | ≥ 50 fills in 90 days | Task spec. Below 50 fills neither the markout nor the PnL is estimable. Minimum observed among passers: 117 (95dd806f, fails on hold); the only sub-50 wallet is 75dacaf3 (4 fills). |
| Median-hold floor | ≥ 1h (median FIFO round-trip hold) | Task spec + ledger ("copying wallets with median hold < 1h" is in Stop-doing). 10 wallets fail the floors, 9 for having no closed round trip at all. |

## Fill signing (corrected mid-run — read this first)

| Parameter | Value | Why |
|---|---|---|
| Sign source | `dir` field (`Open Long`/`Close Short`/`Buy`/`Short > Long` → +1; `Open Short`/`Close Long`/`Sell`/`Long > Short` → −1) | `startPosition` replay over all 383,998 fetched fills: dir-based signs reproduce the running position on **81,355/81,407** BTC/ETH/HYPE fills (52 residuals are same-millisecond ordering ties). |
| Fallback | `side`, with the CORRECTED mapping (A = sell −1, B = buy +1) | Used only for directionless dirs (`Settlement`, `Spot Dust Conversion`: 15 fills in 383,998) or a missing `dir`. The batch-57 mapping (A = buy) is backwards — see the joint distribution below. |
| Evidence | Joint distribution over 383,998 fills | Side "A" pairs ONLY with sell-side dirs (`Close Long` 155,586; `Open Short` 27,882; `Sell` 3,467); side "B" ONLY with buy-side dirs (`Open Long` 168,786; `Close Short` 26,608; `Buy` 1,472). Side-based signs reproduce the position on 95/81,407 fills. |
| What it changes | Markouts (negated vs batch 57), the book's open/close decomposition, NOT PnL or median holds | PnL sums `closedPnl`/fees (no sign); FIFO holds are invariant under a global sign flip. Batch 57's markouts are negated and its gate-A verdicts do not stand as computed. |
| Flip fills | `Long > Short` → −1, `Short > Long` → +1 | A flip fill's position change is the full signed size (−sz / +sz). |

## Fill rule (book)

| Parameter | Value | Why |
|---|---|---|
| Entry order | ALO (maker) limit at the leader's fill price, inverted side | Task spec + ledger experiment #3 (maker execution is the largest cost lever: 0.015%/side vs 0.045% taker). |
| Copy latency | one 1h bar | The fill is observed after the fact; the order is live for the NEXT 1h bar. A 1h granularity is the finest the local cache supports. |
| Fill test | short: next bar high ≥ px; long: next bar low ≤ px | The bar's range proves the price traded at our limit. No test on exits (the leader's own fill proves the price traded). Missed entries: 158/693 (22.8%). |
| Missed entries | counted, never chased | Chasing converts a maker entry into a taker entry at a worse price — the follower-gap killer. |
| Slippage cap | 0.1% adverse on fill price (short px × 0.999, long px × 1.001) | Task spec. A maker limit filled at its own price pays no slippage; the cap is the conservative adverse case, applied uniformly to entries and exits. |
| Exit | mirrored-inverted exactly when the leader exits, at the leader's exit price | Task spec + ledger ("mirror exits exactly"). Exit fills are not touch-tested. |
| Close fraction | leader close of fraction `close_sz / \|position\|` closes the same fraction of fade lots (FIFO) | Keeps the fade position exactly proportional to the leader's position; a full leader close closes the fade lots exactly (no dust from the slippage-cap price gap). |
| Pre-window positions | seeded from each fill's `startPosition` | Closes of positions opened before the window produce no fade exit — there is no fade lot to close. Counted as skipped exits (740 in this run). |
| Position tracking fix | remaining position after a close is `pos − close_sz × sign(pos)` | Batch-57 book set `pos = 0.0` after ANY close, losing the remainder on partial closes (952 spurious mismatches on one wallet). Fixed in the fade_v2 copy; book economics verified identical before/after (1,943 trades, +$2,727.13); `position_mismatches` now 0 on all four books. |
| Concurrent open lots | NO CAP (known flaw) | The book opens a fresh $500 lot per leader open. aac091f5 ends with 202 open lots ($101,000 notional). A cap (e.g. max 10 lots / $5,000 per wallet) is the obvious next change. |

## Sizing & costs

| Parameter | Value | Why |
|---|---|---|
| Notional per faded trade | **$500 fixed** | Task spec: half size. Fixed, not scaled to the leader's size — the fade is a bet on the wallet being bad, not a mirror of its risk. |
| Maker fee | 0.00015/side on each filled leg's notional | Hyperliquid base-tier maker fee (ledger Fee math). Entry leg: 0.00015 × $500; exit leg: 0.00015 × exit notional. Partial closes fee pro-rata. Total book fees: $46.89 on 1,943 trades. |
| Funding | not modelled | Fade holds are hours-to-days (median leader hold 251–917h for eligible wallets); funding over a 20-day window on $500/trade is second-order vs the entry/exit edge, and the leader's fills carry no funding data. Flagged, not hidden. |

## 2000-fill cap handling

Plain `userFills` returns at most the most recent 2,000 fills — a
silent truncation for high-frequency wallets. This run fetches via
**`userFillsByTime` in 30-day chunks** instead, and any chunk
returning exactly 2,000 fills is **subdivided recursively** (halved
until chunks return < 2,000 or the range is under 1h, in which case
it is recorded as truncated). Result: 383,998 fills recovered;
cross-checked against plain `userFills` with **0 missing for 54/55
wallets**. The exception is LB-0x73ce82fb: 642 LINK fills missing,
all inside one 52-second burst on 2026-11-02 04:33 UTC (>2,000
fills/hour). Four wallets are truncated (b581d667, 73ce82fb,
53969485, dd7a3723); their 90-day PnLs are partial, and none is
eligible, so no verdict depends on a truncated wallet.

## Fetch budget & timebox

| Parameter | Value | Why |
|---|---|---|
| Per-wallet call budget | 120 `userFillsByTime` calls | Leaderboard wallets can be hyperactive (up to ~30k fills/90d observed); a wallet that needs more calls is recorded attempted-but-unusable instead of stalling the run. No wallet hit the budget in this run (all 55 usable). |
| Global fetch timebox | 25 minutes for the wallet loop | Task spec. All 55 wallets were attempted and usable inside it; 0 not-attempted. |
| Chunk size | 30 days (3 chunks per wallet) | Fewer calls than batch 57's 15-day chunks; subdivision still guards the 2,000 cap. |

## Gate (book)

| Parameter | Value | Why |
|---|---|---|
| Book gate | net-positive after fees over **≥ 100 faded trades** | Task spec. Below 100 trades the book PnL is noise (cf. ledger: thin winners are hypotheses, not edges). This run: 1,943 trades, net +$2,727.13 — a technical PASS, but one-wallet-driven and horizon-fragile (see BACKTEST.md); do NOT graduate on this print. |

## What was NOT tuned

No threshold above was moved after seeing the run. The bottom-decile
cutoffs (−0.006666 at 10min, −0.008106 at 15min) are computed from
the data (ranks, not fitted constants), and the $500 / 0.1% / 0.015%
values are spec constants. The two mid-run corrections (dir-based
signs, partial-close tracking) were forced by the position
arithmetic and verified not to be PnL-tuned: the sign fix was
decided by the `startPosition` replay before the corrected book
ran, and the tracking fix left the book economics byte-identical.
The one post-hoc observation — that the 10min gate's star wallet
fails the 15min gate and the worst-markout wallet is the worst
fade — is reported as a caveat, not used to re-pick a horizon that
would flatter the book.
