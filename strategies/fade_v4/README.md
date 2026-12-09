# fade_v4 — Fade-the-Loser Paper Book, v4

Ledger experiment #4 (batch 60). Batch 59's `fade_v3` fixed the
window overlap and added the open-lot caps, but found only ONE
eligible wallet (winning-fortunes), 37 faded trades, +$37.07
scratch — the fade thesis is still untested at any meaningful
sample size. v4's delta is the UNIVERSE, not the mechanics:
**15 vaults + top-80 leaderboard wallets by 30-day volume
(95 wallets, the same universe as `slow_copy_v3`)**, and the sim
window extended one day to 2026-12-09 14:00 UTC.

## Result

**FAIL — net −$41,605.57 on 46,026 trades (gross −$38,074.59,
fees $3,530.98), PF 0.60, win rate 47.7%, expectancy −$0.90/trade.**
Three eligible wallets (winning-fortunes +$37.07 on 37 trades —
reproduces v3 exactly; LB#50 0x524ed67d −$40,359.89 on 34,780
trades, 75.6% of the book; LB#77 0xbd906f69 −$1,282.76 on 11,209
trades). Ex-top-wallet net −$41,642.65. The widened 95-wallet
universe worked (3 eligible vs v3's 1) and the book cleared the
100-trade gate by two orders of magnitude — and lost on price,
not fees. New finding: the inherited 50-lot open cap is broken
under partial closes (736 true open lots at window end vs the
counter's peak of 50); see BACKTEST.md.

## Mechanism

For each fade-eligible wallet, take the OPPOSITE side of the
leader's fills inside the simulation window (2026-11-18 14:00 →
2026-12-09 14:00 UTC):

| Leader does | We do |
|---|---|
| Opens long | SHORT at the leader's fill price (ALO maker) |
| Opens short | LONG at the leader's fill price (ALO maker) |
| Closes any position | Close the mirrored fade position at the leader's exit price |

* **Entry (inverted, maker):** limit at the leader's fill price,
  inverted side. Copy latency is one 1h bar: the order is live for
  the NEXT 1h bar and fills iff that bar's range touches the entry
  price (high ≥ px for a short, low ≤ px for a long). Otherwise the
  entry is MISSED — counted, never chased.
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
  count, hold time) but are skipped by the book.
* **Caps (from v3):** max **50 open fade lots** book-wide and no
  wallet over **25% of faded trades** (enforced once ≥4 wallets
  have opened lots and the book has ≥8 entries).

A leader close of fraction `close_sz / |position|` closes the same
fraction of the fade lots (FIFO), so a full leader close closes the
fade lots exactly — no dust left over from the slippage-cap price gap.
Closes of pre-window positions (seeded from each fill's
`startPosition`) correctly produce no fade exit: there is no fade lot
to close.

## What changed vs batch 59 (`fade_v3`)

1. **Universe widened 55 → 95 wallets.** 15 vaults + top-80
   leaderboard wallets by month volume (v3: top-40). Batch 59's
   volume ranking left 21/40 wallets with zero screen fills; the
   widened universe doubles the discovery surface for the dual
   gate.
2. **Sim window extended one day** (Nov 18 → Dec 9, 21 days) to
   use the full candle cache (last bar Dec 9 13:00 UTC).
3. **Transport hardened (curl).** The shared urllib `post_info`
   does not retry `http.client.IncompleteRead`, and this VM drops
   mid-read on moderately large responses: the leaderboard dump
   (~39MB), the 15m `candleSnapshot` replies (~700KB), and the
   `userFillsByTime` chunks (~375KB) all died in the first three
   attempts. All live fetching in v4 (leaderboard, 15m/5m
   candles, paged fills, cross-check fills) now goes through
   curl with retries; the urllib originals are kept only as a
   fallback for the leaderboard. The mechanics are untouched —
   the curl twins mirror the v2/v3 functions call for call.
4. Everything else is unchanged from v3: non-overlapping
   90-day screen (Aug 20 → Nov 18) ending exactly at the sim
   start, dual gate (bottom-decile 15min markout + net-PnL-
   negative), ≥50 fills and median-hold ≥1h floors, $500/trade,
   maker fees, both caps.

## The dual gate — why BOTH conditions

A wallet is fade-eligible iff, over the 90 days 2026-08-20 14:00 →
2026-11-18 14:00 UTC:

* **(a)** its notional-weighted 15min markout (15m candles, Oct 18 →
  Nov 18 window) is in the **bottom decile** of the scored universe,
  AND
* **(b)** its **net PnL is negative after fees** (Σ closedPnl − Σ fees),

plus feasibility floors: **≥ 50 fills** in the window and **median
round-trip hold ≥ 1h**.

Fill signs come from `dir` first (side "A" is the ASK side — the
user sold — proven by the 383,998-fill `startPosition` replay in
batch 58); the regression test asserts a side-"A" "Close Long"
closes the fade lot. See CALIBRATION.md for the evidence.

## Data & completeness

* Live Hyperliquid info API via curl (see "Transport hardened"
  above): `userFillsByTime` in 30-day chunks (0.5s between calls,
  per-wallet budget 120 calls, recursive subdivision of 2,000-fill
  chunks). Cross-check: every plain-`userFills` fill inside the
  window appears in the paged set.
* Wallet list: 15 vaults verbatim from
  `strategies/markout_universe/vault_targets.json` + 80
  leaderboard wallets by month volume (addresses in `results.json`
  `fetch_log`).
* Markouts scored on BTC/ETH/HYPE fills only (the coins with candle
  coverage); PnL, trade count and hold time use all fills.
* Run: `python3 -m strategies.fade_v4.run_backtest [--cache-dir DIR]`
  from the repo root. Tests (no network, all HTTP mocked):
  `python3 -m unittest discover -s strategies/fade_v4 -t .`
  (29 tests green, including with HOME pointed at an empty dir).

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

* `eligibility.py` — windows, curl transport (`post_info_curl`,
  `fetch_15m_candles_curl`, `fetch_5m_candles_curl`,
  `fetch_fills_paged_budgeted_curl`, `fetch_user_fills_curl`),
  dual-gate screening (re-exported from fade_v3/v2).
* `book.py` — capped inverted-mirror simulation, re-exported
  unchanged from `fade_v3.book`.
* `run_backtest.py` — end-to-end run: fetch → screen → sim fetch →
  validation → capped book → verdict.
* `test_fade_v4.py` — 29 unit tests, all HTTP mocked (includes
  regression tests for the sign fix, both v3 caps, the curl
  transport, and the leaderboard fetch).
* `BACKTEST.md` — the real numbers. `CALIBRATION.md` — every
  threshold and why. `results.json` — machine-readable run output.
