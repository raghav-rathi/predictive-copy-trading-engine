# fade_v4 — Calibration

Every threshold, its value, and why. No parameter was tuned to PnL:
the numbers below were fixed from the task spec, the repo ledger, and
the data constraints before the run. The two changes vs fade_v3
(widened universe, one-day-longer sim window) were specified before
the run; none was moved after seeing the book.

## Windows (verified with `date -d`, UTC)

| Parameter | Value | Why |
|---|---|---|
| Screening window (PnL, fills, holds) | 2026-08-20 14:00 → 2026-11-18 14:00 UTC (90 days) | Task spec, unchanged from v3. Ends EXACTLY when the sim window starts — the batch-58 overlap is removed. 1795010400 − 90×86400 = 1787234400. |
| Simulation window | 2026-11-18 14:00 → 2026-12-09 14:00 UTC (21 days) | Task spec. One day longer than v3 (to Dec 8) to use the full candle cache (last bar Dec 9 13:00 UTC). Sim fills are fetched separately from screen fills (different window), not sliced from one fetch. |
| Markout window | 2026-10-18 09:15 → 2026-11-18 14:00 UTC (~31 days) | **Forced by the API.** 15m candles reach back ~52 days (5,000 × 15min); the first available 15m bar in this run is 2026-10-18 09:15 UTC (HYPE; BTC 10:45, ETH 11:00). Ends exactly at the sim start; no screening input comes from the sim window. |
| 15m candle fetch pad | +48h past the screen end (to 2026-11-20 14:00 UTC) | Markouts of the last screen fills look 15–30min forward; the pad scores them. These are market prices, not sim fills. |

## Why 15m candles (the forced grid change — unchanged from v3)

| Fact | Evidence |
|---|---|
| 5m candles do not exist for the screen window | Live probe 2026-12-08: `candleSnapshot` 5m over 2026-08-20 → 2026-11-18 returns `[]`. The API serves only the most recent ~5,000 5m bars (~17.4 days); the earliest 5m bar is ~2026-11-21 — INSIDE the sim window. Scoring the screen with 5m candles would reintroduce the overlap this unit exists to remove. |
| 15m candles reach back ~52 days | This run: 15m over the screen window returns 5,005–5,012 bars per coin, first 2026-10-18 09:15 UTC, last 2026-12-09 14:00 UTC. |
| Consequence | Gate (a) is a ~31-day 15min markout (effective horizon 15–30min, mean ~22.5min: price(t+15min) is the open of the first 15m bar at/after t+15min), not fade_v2's ~17-day 10min markout. The horizon moved because the grid moved; the gate structure (bottom decile + net-negative) is unchanged. |

## Universe (v4 delta)

| Parameter | Value | Why |
|---|---|---|
| Source | `https://stats-data.hyperliquid.xyz/Mainnet/leaderboard` (static JSON) | There is NO `{"type": "leaderboard"}` info-API endpoint — posting that returns HTTP 422. |
| Selection | Top 80 by **month volume** (`vlm`, 30-day window), excluding the 15 vaults | Task spec — same universe as `slow_copy_v3`. Volume, not PnL: leaderboard PnL selects for leverage and luck (ledger failure taxonomy); volume predicts fill counts, which is what the screen needs. Discovery only — the dual gate is computed from fills, never from leaderboard numbers. |
| Vaults | 15, verbatim from `strategies/markout_universe/vault_targets.json` | Same list as the live paper tracker / fade_v2 / fade_v3. |
| Leaderboard rows | 47,858 in the Dec 9 dump | Fetched via curl (see "Transport" below); cached to the run's `--cache-dir` as `leaderboard.json`. |

## Dual gate (unchanged from batch 57/58/59)

| Parameter | Value | Why |
|---|---|---|
| Gate (a): markout decile | bottom decile (10th percentile, linear interpolation) of the scored universe | Task spec. Mirrors Zhai's toxic top tail. Threshold is computed from the data (ranks, not a fitted constant) — see BACKTEST.md for this run's value. |
| Gate (a): markout horizon | **15min primary, 30min robustness**, from 15m candles | 15m quantisation: 15min means 15–30min (mean ~22.5min), 30min means 30–45min (mean ~37.5min). NO 1h-bar-close proxy anywhere in this unit (batch 57's proxy failed validation, ρ = −0.15). |
| Gate (a): min scored fills | 10 | A markout from fewer fills is noise. |
| Gate (b): net PnL | Σ closedPnl − Σ fees < 0 over 90 days | Task spec. Realised-only: open positions' unrealised PnL is excluded because it is not booked. |
| Trade-count floor | ≥ 50 fills in 90 days | Task spec. Below 50 fills neither the markout nor the PnL is estimable. |
| Median-hold floor | ≥ 1h (median FIFO round-trip hold) | Task spec + ledger ("copying wallets with median hold < 1h" is in Stop-doing). |

## Fill signing (unchanged from fade_v2 — the batch-57 correction)

| Parameter | Value | Why |
|---|---|---|
| Sign source | `dir` field (`Open Long`/`Close Short`/`Buy`/`Short > Long` → +1; `Open Short`/`Close Long`/`Sell`/`Long > Short` → −1) | `startPosition` replay over all 383,998 batch-58 fills: dir-based signs reproduce the running position on **81,355/81,407** BTC/ETH/HYPE fills (52 residuals are same-millisecond ordering ties). |
| Fallback | `side`, with the CORRECTED mapping (A = sell −1, B = buy +1) | Used only for directionless dirs (`Settlement`, `Spot Dust Conversion`) or a missing `dir`. The batch-57 mapping (A = buy) is backwards: side "A" pairs ONLY with sell-side dirs. |
| Regression test | `test_maker_close_long_closes_fade_lot` | A leader "Close Long" with side "A" must CLOSE the fade lot opened by its "Open Long" — the batch-57 parser would open a second lot instead. |

## Fill rule (book — unchanged from v3)

| Parameter | Value | Why |
|---|---|---|
| Entry order | ALO (maker) limit at the leader's fill price, inverted side | Task spec + ledger (maker execution is the largest cost lever: 0.015%/side vs 0.045% taker). |
| Copy latency | one 1h bar | The fill is observed after the fact; the order is live for the NEXT 1h bar. A 1h granularity is the finest the local cache supports. |
| Fill test | short: next bar high ≥ px; long: next bar low ≤ px | The bar's range proves the price traded at our limit. No test on exits (the leader's own fill proves the price traded). |
| Missed entries | counted, never chased | Chasing converts a maker entry into a taker entry at a worse price — the follower-gap killer. |
| Slippage cap | 0.1% adverse on fill price (short px × 0.999, long px × 1.001) | Task spec. A maker limit filled at its own price pays no slippage; the cap is the conservative adverse case, applied uniformly to entries and exits. |
| Exit | mirrored-inverted exactly when the leader exits, at the leader's exit price | Task spec + ledger ("mirror exits exactly"). Exit fills are not touch-tested. |
| Close fraction | leader close of fraction `close_sz / \|position\|` closes the same fraction of fade lots (FIFO) | Keeps the fade position exactly proportional to the leader's position; a full leader close closes the fade lots exactly (no dust from the slippage-cap price gap). |
| Pre-window positions | seeded from each fill's `startPosition` | Closes of positions opened before the window produce no fade exit — there is no fade lot to close. Counted as skipped exits. |
| Position tracking | remaining position after a close is `pos − close_sz × sign(pos)` | Batch-57 book set `pos = 0.0` after ANY close, losing the remainder on partial closes. Fixed in the fade_v2 copy; carried here. |

## Caps (from v3 — the batch-58 fix)

| Parameter | Value | Why |
|---|---|---|
| Max open lots (book-wide) | **50** | Batch 58 ended with 220 open lots ($110,000 notional) and no cap. The book never holds more than 50 open fade lots; entries at the cap are skipped (counted `entries_capped_open_lots`), never chased; entries resume as lots close. Peak open lots is reported in the combined summary. |
| Max wallet share of faded trades | **25%** | Batch 58's book was 52% one wallet by trades. Enforced at entry time once ≥4 wallets have opened lots and the book has ≥8 entries (warm-up); blocked entries counted `entries_capped_wallet_share`. The four-wallet floor is a pigeonhole constraint: with fewer than four active wallets the 25% shares cannot sum to 100%, so the cap is unsatisfiable and does not bind. The cap also only bounds growth AFTER it activates — warm-up entries can leave a wallet above 25% at the end. |
| What actually enforces "no single-wallet book" | **Ex-top-wallet net > 0 is part of the gate** | The caps throttle; the gate decides. The book passes only if headline net > 0 AND ex-top-wallet net > 0 over ≥100 trades. |

## Sizing & costs

| Parameter | Value | Why |
|---|---|---|
| Notional per faded trade | **$500 fixed** | Task spec: half size. Fixed, not scaled to the leader's size — the fade is a bet on the wallet being bad, not a mirror of its risk. |
| Maker fee | 0.00015/side on each filled leg's notional | Hyperliquid base-tier maker fee (ledger Fee math). Entry leg: 0.00015 × $500; exit leg: 0.00015 × exit notional. Partial closes fee pro-rata. |
| Funding | not modelled | Fade holds are hours-to-days; funding over a 21-day window on $500/trade is second-order vs the entry/exit edge, and the leader's fills carry no funding data. Flagged, not hidden. |

## Transport (new in v4 — the reliability fix)

| Fact | Evidence |
|---|---|
| Shared urllib `post_info` does not retry `IncompleteRead` | It catches only URLError / ConnectionError / TimeoutError (and 429 HTTPError). `http.client.IncompleteRead` is none of those, so one dropped response kills the run. |
| This VM drops mid-read on moderately large responses | First fade_v4 attempt, 2026-12-09: leaderboard dump (~39MB) died at ~34MB; 15m `candleSnapshot` (~700KB) died at ~405KB; `userFillsByTime` chunk (~375KB) died at ~282KB — three consecutive times on the same chunk, so retrying the urllib call does not help. |
| curl fetches the same ranges cleanly | Verified live 2026-12-09: the 10-day SOL `fundingHistory` chunk (21.6KB), the 39MB leaderboard dump, and the 15m candle snapshots all fetch first-try via curl. |
| Fix | All live fetching in v4 goes through `post_info_curl` (curl subprocess, 3 attempts, backoff): `fetch_15m_candles_curl`, `fetch_5m_candles_curl`, `fetch_fills_paged_budgeted_curl`, `fetch_user_fills_curl`, plus the curl-first leaderboard fetch in `run_backtest.py` (urllib fallback retained). The curl twins mirror the v2/v3 functions call for call — same chunking, subdivision, dedup, budget, and `meta` keys. Unit-tested with mocked subprocess (29 tests). |

## 2000-fill cap handling

Plain `userFills` returns at most the most recent 2,000 fills — a
silent truncation for high-frequency wallets. This run fetches via
**`userFillsByTime` in 30-day chunks** instead, and any chunk
returning exactly 2,000 fills is **subdivided recursively** (halved
until chunks return < 2,000 or the range is under 1h, in which case
it is recorded as truncated). Cross-checked against plain
`userFills` (see BACKTEST.md for the missing counts).

## Fetch budget & timebox

| Parameter | Value | Why |
|---|---|---|
| Per-wallet call budget | 120 `userFillsByTime` calls | Same as fade_v2/v3. A wallet that needs more calls is recorded unusable instead of stalling the run. |
| Global screen-fetch timebox | 45 minutes for the wallet loop (v3: 25 min for 55 wallets) | 95 wallets need more time; wallets not reached in time are recorded not-attempted. |
| Sim-fetch timebox | 20 minutes (separate, after screening) | Raised from 10 min after the first full run: the 10-min box expired with 7 gate-B passers unattempted (incl. eligible LB#77), and the book crashed on the missing wallet (KeyError — the shared engine only creates counters for wallets it sees fills from). The runner now excludes eligible-but-unfetched wallets explicitly (recorded in `results.json` as `eligible_excluded_no_sim_fills`) instead of crashing. |
| Chunk size | 30 days | Fewer calls than batch 57's 15-day chunks; subdivision still guards the 2,000 cap. |
| Pacing | 0.5s between API calls | Task spec (polite; sibling batch-60 units share the API). |
| Memory | `del lb_rows` after universe build | The previous attempt died silently mid-screen (suspected OOM) while holding the ~48k-row parsed leaderboard dump plus growing fills; the cell shares memory with sibling batch-60 jobs. |

## Gate (book)

| Parameter | Value | Why |
|---|---|---|
| Book gate | net-positive after fees over **≥ 100 faded trades AND ex-top-wallet net-positive** | Task spec. The ex-top-wallet leg is new in v3: batch 58 passed the headline leg (+$2,727.13) while ex-top-wallet was −$1,363.68. Below 100 trades the book PnL is noise. Verdict in BACKTEST.md. |

## What was NOT tuned

No threshold above was moved after seeing the run. The bottom-decile
cutoffs are computed from the data (ranks, not fitted constants),
and the $500 / 0.1% / 0.015% / 50-lot / 25%-share values are spec
constants. The 15min horizon (vs fade_v2's 10min) was forced by the
5m candle retention limit, decided by the live probe before the run,
not by the book's PnL.
