# fade_v3 — Fade-the-Loser Paper Book, v3

Ledger experiment #4 (batch 59). Batch 58's `fade_v2` technically
passed its gate (+$2,727.13, PF 2.27) but was carried by a single
wallet (LB-0xaac091f5 +$4,090.81; ex-it the book is −$1,363.68),
ended with 220 open fade lots and NO open-lot cap, and its 90-day
screen OVERLAPPED its 20-day sim window. This unit fixes all three
— and the honest result is a FAIL: 37 faded trades, net +$37.07,
on a single eligible wallet.

## Mechanism

For each fade-eligible wallet, take the OPPOSITE side of the leader's
fills inside the simulation window (2026-11-18 14:00 → 2026-12-08
14:00 UTC):

| Leader does | We do |
|---|---|
| Opens long | SHORT at the leader's fill price (ALO maker) |
| Opens short | LONG at the leader's fill price (ALO maker) |
| Closes any position | Close the mirrored fade position at the leader's exit price |

* **Entry (inverted, maker):** limit at the leader's fill price,
  inverted side. Copy latency is one 1h bar: the order is live for
  the NEXT 1h bar and fills iff that bar's range touches the entry
  price (high ≥ px for a short, low ≤ px for a long). Otherwise the
  entry is MISSED — counted, never chased (5/31 missed, 16.1%).
* **Fill price:** the limit price worsened by the 0.1% slippage cap
  (short at px × 0.999, long at px × 1.001). A maker limit filled at
  its own price pays no slippage; the cap is the conservative adverse
  case, applied uniformly.
* **Exit:** mirrored-inverted exactly when the leader exits, at the
  leader's exit fill price with the same 0.1% adverse cap. No touch
  test on exits: the leader's own fill proves the price traded.
* **Size:** HALF SIZE — fixed **$500 notional per faded trade**,
  regardless of the leader's size.
* **Costs:** maker fee 0.015%/side on each filled leg (entry notional
  and exit notional separately).
* **Scope:** only BTC/ETH/HYPE fills can be faded — the entry touch
  rule needs the local 1h candle cache, which covers only those three
  coins. Fills in other coins count toward screening (PnL, trade
  count, hold time) but are skipped by the book (242 skipped in
  this run, all from the one eligible wallet).

A leader close of fraction `close_sz / |position|` closes the same
fraction of the fade lots (FIFO), so a full leader close closes the
fade lots exactly — no dust left over from the slippage-cap price gap.
Closes of pre-window positions (seeded from each fill's
`startPosition`) correctly produce no fade exit: there is no fade lot
to close (0 skipped exits in this run).

## What changed vs batch 58 (`fade_v2`)

1. **Non-overlapping windows.** The 90-day screen
   (2026-08-20 14:00 → 2026-11-18 14:00 UTC) ENDS exactly when the
   20-day sim window STARTS (2026-11-18 14:00 → 2026-12-08 14:00
   UTC). Sim fills are fetched in a separate pass. No screening
   input comes from the sim window — the batch-58 in-sample caveat
   is gone.
2. **Open-lot caps.** Max **50 open fade lots book-wide** (batch 58
   ended at 220) and no wallet over **25% of faded trades**,
   both enforced at entry time across wallets in time order
   (`simulate_book` runs all eligible wallets through one shared
   engine). Blocked entries are counted, never chased. The
   25%-share cap applies only once ≥4 wallets have opened lots
   (pigeonhole: with fewer active wallets the shares cannot sum to
   100%); the ex-top-wallet gate is the binding protection below
   that. This run's book peaked at 8 open lots with one wallet, so
   neither cap bound — the caps are implemented and unit-tested,
   not live-tested.
3. **Markout grid 5m → 15m, horizon 10min → 15min.** Verified live
   2026-12-08: a 5m `candleSnapshot` over the screen window returns
   `[]` — the API serves only the most recent ~5,000 5m bars, so
   the earliest 5m bar is ~2026-11-21, inside the sim window.
   Scoring the screen with 5m candles would reintroduce the
   overlap. 15m candles reach back ~52 days (first bar 2026-10-17
   09:30 UTC), so gate (a) is a ~32-day 15min markout (effective
   15–30min) over the tail of the screen. 30min is the robustness
   horizon. The 15m markouts are validated against 5m-derived
   markouts at the same 15min horizon on sim-window fills where
   both grids exist — Spearman ρ = 1.00, but over only 3 wallets:
   inconclusive, not a pass.
4. **Universe: volume-ranked, not worst-PnL.** 15 vaults + top-40
   leaderboard wallets by 30-day volume (month `vlm`), via
   `markout_universe/fetch.py`. Volume predicts fill counts;
   leaderboard PnL selects for leverage and luck. The volume
   ranking backfired on coverage: 21 of the 40 have 0 fills in
   the screen window, and only 20/54 screened wallets are
   markout-scored at all.
5. **The gate grew a leg.** PASS now requires net-positive after
   fees over ≥100 trades AND ex-top-wallet net-positive. Batch 58
   would have failed the new leg (ex-aac091f5 −$1,363.68).

## The dual gate — why BOTH conditions

A wallet is fade-eligible iff, over the 90 days 2026-08-20 14:00 →
2026-11-18 14:00 UTC:

* **(a)** its notional-weighted 15min markout (15m candles, Oct 17 →
  Nov 18 window) is in the **bottom decile** of the scored universe
  (threshold −0.001593), AND
* **(b)** its **net PnL is negative after fees** (Σ closedPnl − Σ fees),

plus feasibility floors: **≥ 50 fills** in the window and **median
round-trip hold ≥ 1h**.

Fill signs come from `dir` first (side "A" is the ASK side — the
user sold — proven by the 383,998-fill `startPosition` replay in
batch 58); the regression test asserts a side-"A" "Close Long"
closes the fade lot. See CALIBRATION.md for the evidence.

## Honest verdict vs the gate

**FAIL — 37 faded trades, gate needs ≥100.** The book is
net-positive (+$37.07, PF 1.23, expectancy +$1.00/trade) but on
37 trades from a single eligible wallet, winning-fortunes — the
first vault ever to pass the dual gate (markout 15min −0.00294,
30min −0.00230, net −$24,365 over 90 days, median hold 63.9h, on
20 scored fills). Ex-top-wallet net is $0.00 by construction.
The caps never bound (peak 8 open lots), the validation is n=3,
and the +$37.07 is a scratch. Do not graduate.

The run's real findings are about the design, not the PnL: the
non-overlapping screen works end-to-end; volume-ranked discovery
mismatches a historical screen window (21/40 wallets with zero
screen fills); the decile threshold is universe-dependent
(−0.001593 here vs −0.006666 in batch 58 — different scored sets,
do not compare thresholds across batches); and the fade thesis
remains untested at any meaningful sample size.

## Data & completeness

* Live Hyperliquid info API, `userFillsByTime` in 30-day chunks
  (0.5s between calls, retry up to 3×, per-wallet budget 120
  calls). Any chunk returning exactly 2000 fills is subdivided
  recursively. Cross-check: every plain-`userFills` fill inside
  the window appears in the paged set — **0 missing for every
  usable wallet**.
* Wallet list: 15 vaults verbatim from
  `strategies/markout_universe/vault_targets.json` + 40
  leaderboard wallets by month volume (addresses in `results.json`
  `fetch_log`). One wallet unusable (LB#11 0x1f250df5 — 120-call
  budget, 58,302 partial fills); three truncated (LB#15, LB#23,
  LB#33); none affects an eligibility verdict.
* Markouts scored on BTC/ETH/HYPE fills only (the coins with candle
  coverage); PnL, trade count and hold time use all fills.
* Run: `python3 -m strategies.fade_v3.run_backtest [--cache-dir DIR]`
  from the repo root. Tests (no network, all HTTP mocked):
  `python3 -m unittest discover -s strategies/fade_v3 -t .`
  (27 tests green, including with HOME pointed at an empty dir).

## Sources

* Repo ledger: `AGENTS.md` — experiment #4 (fade-the-loser paper
  book), the failure taxonomy (leaderboard-PnL ranking selects for
  leverage and luck; copying sub-1h traders is uncopyable), and the
  fee math (maker 0.015%/side).
* Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026),
  https://arxiv.org/pdf/2608.04373v2.pdf — notional-weighted
  10-second markout rankings persist across adjacent 10-day windows
  (Spearman ρ ≈ 0.52); top-ventile wallets show ~+3.1bp markouts.
  The persistence result is the premise for scoring wallets by
  markout at all; the bottom decile is this experiment's mirror
  image of Zhai's toxic top tail.
* Hyperliquid leaderboard dump (public static JSON):
  https://stats-data.hyperliquid.xyz/Mainnet/leaderboard — the
  leaderboard page's data source; there is no documented
  `{"type": "leaderboard"}` info-API request (posting one returns
  HTTP 422).

## Files

* `eligibility.py` — windows, 15m-candle paging, dir-based fill
  signing (re-exported from fade_v2), dual-gate screening,
  Spearman helper.
* `book.py` — capped inverted-mirror simulation: one shared engine
  for the whole book (50-lot cap, 25% wallet-share cap),
  `simulate_book` + single-wallet `simulate_fade`.
* `run_backtest.py` — end-to-end run: fetch → screen → sim fetch →
  validation → capped book → verdict.
* `test_fade_v3.py` — 27 unit tests, all HTTP mocked (includes
  regression tests for the sign fix, the partial-close fix, and
  both v3 caps).
* `BACKTEST.md` — the real numbers. `CALIBRATION.md` — every
  threshold and why. `results.json` — machine-readable run output.
