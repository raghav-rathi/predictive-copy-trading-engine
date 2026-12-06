# fade_loser_book — Calibration

Every threshold, its value, and why. No parameter was tuned to PnL:
the numbers below were fixed from the task spec, the repo ledger, and
the data constraints before the run, and the run's outcome (no
eligible wallet) did not move any of them.

## Screening window

| Parameter | Value | Why |
|---|---|---|
| Screening window | 2026-09-07 00:00 → 2026-12-06 14:00 UTC (90 days) | Task spec. Long enough for ≥50 trades per wallet and a stable markout; short enough that the wallet set is the current vault universe. |
| Simulation window | 2026-11-16 14:00 → 2026-12-06 14:00 UTC (20 days) | Task spec. Subset of the screening window — see the in-sample caveat in BACKTEST.md; screen on the pre-window in a rerun. |
| Wallet universe | 15 vaults from `paper_targets.json` | Task spec (verbatim addresses). The live paper-test universe, not a cherry-picked loser list. |

## Dual gate

| Parameter | Value | Why |
|---|---|---|
| Gate (a): markout decile | bottom decile (10th percentile, linear interpolation) of the scored universe | Task spec. Mirrors Zhai's toxic top tail: the edge, if any, lives in the tail, not the median. With 15 wallets this admits ~2 wallets — noisy by construction; a wider universe would stabilise it. |
| Gate (a): markout horizon | 1h-bar-close proxy (see below) | The spec's 60s horizon is not computable over 90 days (see "Markout horizon"). |
| Gate (a): min scored fills | 10 | A markout from fewer fills is noise. Minimum observed in-run was 56 (Vapor Vault), so the floor bound for nobody. |
| Gate (b): net PnL | Σ closedPnl − Σ fees < 0 | Task spec. Realised-only: open positions' unrealised PnL is excluded because it is not booked. |
| Trade-count floor | ≥ 50 fills in 90 days | Task spec. Below 50 fills neither the markout nor the PnL is estimable. Minimum observed: 386 (Vapor Vault). |
| Median-hold floor | ≥ 1h (median FIFO round-trip hold) | Task spec + ledger ("copying wallets with median hold < 1h" is in Stop-doing). Fading sub-1h noise is uncopyable: copy latency + missed runaways + fees exceed the edge. Minimum observed: 5.0h (GeorgV). |

## Markout horizon

| Parameter | Value | Why |
|---|---|---|
| Specified horizon | 60s, notional-weighted, signed, from 1m candles | Zhai scores 10s markouts; the task spec asks 60s. Short-horizon markout measures adverse selection at the fill — the wallet's entry skill. |
| Actual horizon used | 1h-bar-close proxy: price = close of the 1h bar containing the fill (effective horizon 0–60 min, mean ~30 min) | **Forced deviation.** Hyperliquid's `candleSnapshot` serves 1m candles only ~3.5 days back (5000-bar cap; verified 2026-12-06, earliest 1m bar 2026-12-03 02:19 UTC). A 90-day 60s markout cannot be computed from this API today. |
| Validation | True 60s markouts from live 1m candles on 2026-12-03 02:19 → 2026-12-06 14:00 UTC; Spearman ρ = −0.15 (n=11) | The proxy FAILED validation (see BACKTEST.md). Do not treat gate (a) as a 60s gate. Re-run with a 1m archive or live-collected 1m candles before trusting the verdict. |
| Markout universe | BTC/ETH/HYPE fills only | Only these coins have candle coverage (local 1h cache for the proxy; live 1m for validation). Fills in other coins are skipped for markout and counted (`n_skipped`). |
| Sign convention | buy: +(px60 − px)/px; sell: −(px60 − px)/px | Standard: positive = price moved the taker's way after the fill. Notional-weighted (px × sz). |

## Fill rule (book)

| Parameter | Value | Why |
|---|---|---|
| Entry order | ALO (maker) limit at the leader's fill price, inverted side | Task spec + ledger experiment #3 (maker execution is the largest cost lever: 0.015%/side vs 0.045% taker). |
| Copy latency | one 1h bar | The fill is observed after the fact; the order is live for the NEXT 1h bar. A 1h granularity is the finest the local cache supports. |
| Fill test | short: next bar high ≥ px; long: next bar low ≤ px | The bar's range proves the price traded at our limit. No test on exits (the leader's own fill proves the price traded). |
| Missed entries | counted, never chased | Chasing converts a maker entry into a taker entry at a worse price — the follower-gap killer. |
| Slippage cap | 0.1% adverse on fill price (short px × 0.999, long px × 1.001) | Task spec. A maker limit filled at its own price pays no slippage; the cap is the conservative adverse case, applied uniformly to entries and exits. |
| Exit | mirrored-inverted exactly when the leader exits, at the leader's exit price | Task spec + ledger ("mirror exits exactly"). Exit fills are not touch-tested. |
| Close fraction | leader close of fraction `close_sz / \|position\|` closes the same fraction of fade lots (FIFO) | Keeps the fade position exactly proportional to the leader's position; a full leader close closes the fade lots exactly (no dust from the slippage-cap price gap). |
| Pre-window positions | seeded from each fill's `startPosition` | Closes of positions opened before the window produce no fade exit — there is no fade lot to close. Counted as skipped exits. |

## Sizing & costs

| Parameter | Value | Why |
|---|---|---|
| Notional per faded trade | **$500 fixed** | Task spec: half size. Fixed, not scaled to the leader's size — the fade is a bet on the wallet being bad, not a mirror of its risk. |
| Maker fee | 0.00015/side on each filled leg's notional | Hyperliquid base-tier maker fee (ledger Fee math). Entry leg: 0.00015 × $500; exit leg: 0.00015 × exit notional. Partial closes fee pro-rata. |
| Funding | not modelled | Fade holds are hours-to-days (median leader hold 5–101h); funding over a 20-day window on $500/trade is second-order vs the entry/exit edge, and the leader's fills carry no funding data. Flagged, not hidden. |

## 2000-fill cap handling

Plain `userFills` returns at most the most recent 2,000 fills — a
silent truncation for high-frequency wallets (winning-fortunes'
most recent 2,000 reach back only to 2026-09-22). This run fetches
via **`userFillsByTime` in 15-day chunks** instead, and any chunk
returning exactly 2,000 fills is **subdivided recursively** (halved
until chunks return < 2,000 or the range is under 1h, in which case
it is recorded as truncated). Result: 84,842 fills recovered
(AIQuantPulse 29,437), cross-checked against plain `userFills`
with **0 missing for all 15 wallets**. If a future wallet ever
truly exceeds 2,000 fills inside a 1-hour chunk, the run reports it
in `truncated_chunks` rather than silently dropping fills.

## Gate (book)

| Parameter | Value | Why |
|---|---|---|
| Book gate | net-positive after fees over **≥ 100 faded trades** | Task spec. Below 100 trades the book PnL is noise (cf. ledger: thin winners are hypotheses, not edges). This run: 0 trades — INCONCLUSIVE-by-absence, reported as FAIL (no eligible wallet). |

## What was NOT tuned

No threshold above was moved after seeing the run. The bottom-decile
cutoff (−0.001228) is computed from the data (it is a rank, not a
fitted constant), and the $500 / 0.1% / 0.015% values are spec
constants. The one post-hoc observation — that the proxy failed
validation — is reported as a caveat, not used to re-pick a horizon
that would admit a wallet.
