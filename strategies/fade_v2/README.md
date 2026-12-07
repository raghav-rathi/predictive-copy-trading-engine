# fade_v2 — Fade-the-Loser Paper Book, v2

Ledger experiment #4 (batch 58). Fade ONLY wallets that are BOTH
bottom-decile markout AND net-PnL-negative over 90 days, at half
size. Batch 57 found no such wallet among the 15 vaults; this unit
widens the universe to 55 wallets and finds four — and a book that
technically passes its gate while being carried by a single wallet.

## Mechanism

For each fade-eligible wallet, take the OPPOSITE side of the leader's
fills inside the simulation window (2026-11-17 14:00 → 2026-12-07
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
  entry is MISSED — counted, never chased (158/693 missed, 22.8%).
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
  count, hold time) but are skipped by the book (571 skipped across
  the four eligible books).

A leader close of fraction `close_sz / |position|` closes the same
fraction of the fade lots (FIFO), so a full leader close closes the
fade lots exactly — no dust left over from the slippage-cap price gap.
Closes of pre-window positions (seeded from each fill's
`startPosition`) correctly produce no fade exit: there is no fade lot
to close (740 skipped exits in this run).

## What changed vs batch 57 (`fade_loser_book`)

1. **Expanded universe (15 → 55 wallets).** The 15 public vault
   leaders plus the 40 worst 30-day-PnL wallets from the public
   Hyperliquid leaderboard dump
   (`https://stats-data.hyperliquid.xyz/Mainnet/leaderboard` — a
   static JSON file; there is NO `{"type": "leaderboard"}` info-API
   endpoint, it returns HTTP 422). Selection: month volume
   $50k–$20M, account value ≥ $100, worst month PnL first
   (−$8,266,123 … −$1,276,507). The leaderboard is discovery only;
   the dual gate is computed from fills, never from leaderboard PnL.
2. **Markouts from paged 5m candles (10min primary, 15min
   robustness) — no 1h-bar-close proxy.** Batch 57's proxy FAILED
   validation (Spearman −0.15 vs true 60s). The 5m history the API
   serves caps at the most recent 5,000 bars (~17.4 days), so gate
   (a) is computed over Nov 20 → Dec 7 while gate (b) PnL covers
   the full 90 days. The 5m markouts VALIDATE against 1m-derived
   markouts on the overlap (Spearman ρ = 0.92 at 10min, 0.95 at
   15min over 23 wallets).
3. **Fill signs corrected: `dir`, not `side`.** Batch 57 signs fills
   from `side` ("A" = buy). That is backwards — proven by replaying
   all 383,998 fetched fills against `startPosition` (dir-based:
   81,355/81,407 correct; side-based: 95/81,407). Side "A" is the
   ASK side (the user sold). Batch 57's markouts are therefore
   negated and its gate-A verdicts do not stand as computed; the
   book is a copy-and-adapt with dir-based parsing, not an import.
   A second inherited bug (position reset to 0.0 after any close,
   losing the remainder on partial closes) was also fixed in the
   copy. See CALIBRATION.md for the evidence.
4. **Fetch budget + timebox.** Per-wallet cap of 120
   `userFillsByTime` calls and a 25-minute global timebox for the
   wallet loop. All 55 wallets were attempted and usable inside
   it; none hit the budget.

## The dual gate — why BOTH conditions

A wallet is fade-eligible iff, over the 90 days 2026-09-08 14:00 →
2026-12-07 14:00 UTC:

* **(a)** its notional-weighted 10min markout (5m candles, Nov 20 →
  Dec 7 window) is in the **bottom decile** of the scored universe
  (threshold −0.006666), AND
* **(b)** its **net PnL is negative after fees** (Σ closedPnl − Σ fees),

plus feasibility floors: **≥ 50 fills** in the window and **median
round-trip hold ≥ 1h**.

The dual gate matters because the two conditions measure different
things, and either alone misleads:

* **PnL-negative but markout-positive = the overtrader trap.** A
  wallet can have good entries (price moves its way right after it
  trades) and still lose money — terrible exits, overtrading, fees.
  Fading THAT wallet loses: you are fading good entries and then
  eating the same bad exits in reverse. Under corrected signs the
  trap is still present but smaller than batch 57 reported: 8 of
  the 36 gate-B passers are markout-positive, led by LB-0xb581d667
  (−$3,972,193 net, markout +0.00539) and LB-0x53f8f390
  (−$592,488, +0.00542). The biggest losers overall are now
  markout-NEGATIVE (db3a5657 −$4,329,549 at −0.00112; bf046bea
  −$4,168,188 at −0.00261) — most big losers are bad at entries
  AND bad overall. Batch 57's headline (Black Ops/Ultron as the
  most markout-positive wallets) was an artefact of the inverted
  sign: corrected, Black Ops is −0.00239 and Ultron −0.00108.
* **Markout-negative but PnL-positive = good exits save bad entries.**
  LB-0x3ee505ba (−0.00642, +$84,262) and LB-0x53969485 (−0.00584,
  +$86,206) sit just above the gate-A threshold and are net
  profitable anyway. Fading either on markout alone would mean
  fading a wallet whose exits more than compensate.

## Honest verdict vs the gate

**Technical PASS, do not graduate.** The book is net-positive after
fees over ≥100 trades (1,943 trades, **net +$2,727.13**, PF 2.27,
expectancy +$1.40/trade, win 38.3%). But:

* One wallet, LB-0xaac091f5, contributes +$4,090.81 (1,005 trades,
  PF 6.74, win 58.8%). The other two wallets with closed trades
  lose: LB-0xb885ed57 −$1,362.85 (781 trades, PF 0.05, win 17.3%)
  and LB-0x9bbf17b0 −$0.83 (157 trades, PF 0.39). Without aac091f5
  the book is −$1,363.68. The fourth eligible wallet,
  LB-0xbadbb1de, produced zero faded trades (all 404 sim-window
  fills are closes of pre-window positions).
* The PASS is horizon-fragile: at the 15min markout horizon the
  dual gate admits exactly one wallet — b885ed57, the loser.
  aac091f5 (−0.00609 at 15min vs the −0.008106 threshold) does not
  pass at 15min. Within the eligible set, a worse 10min markout
  predicts a WORSE fade (worst markout −0.03934 → PF 0.05) — the
  opposite of the experiment's premise.
* The book ends with 220 open fade lots ($110,000 notional,
  unrealised −$1,363.84) and no cap on concurrent open lots;
  the leaders' median holds (251–917h) exceed the 20-day sim
  window, so closed-trade PnL is a partial view.

The fade thesis is no longer untested — it has its first book, and
the book says: fading the dual-gate tail can work on one wallet and
fail badly on the next, and the 10min markout does not discriminate
between the two. The next iteration needs a per-wallet open-lot cap,
a longer sim window (or faster holders), and a markout horizon that
predicts round-trip fade outcomes — not just a bottom-decile rank.

## Data & completeness

* Live Hyperliquid info API, `userFillsByTime` in 30-day chunks
  (polite ~0.35s between calls, retry up to 3×, per-wallet budget
  120 calls). Any chunk returning exactly 2000 fills is subdivided
  recursively. Cross-check: every plain-`userFills` fill inside the
  window appears in the paged set — **0 missing for 54/55
  wallets**; LB-0x73ce82fb is missing 642 LINK fills from one
  52-second burst on 2026-11-02 04:33 UTC (>2,000 fills/hour).
  Four wallets are truncated (see BACKTEST.md); none is eligible.
* Wallet list: 15 vaults verbatim from
  `/home/hatch/workspace/copy-trading/paper_targets.json` + 40
  leaderboard wallets (addresses in `results.json` `fetch_log`).
* Markouts scored on BTC/ETH/HYPE fills only (the coins with candle
  coverage); PnL, trade count and hold time use all fills.
* Run: `python3 -m strategies.fade_v2.run_backtest [--cache-dir DIR]`
  from the repo root. Tests (no network, all HTTP mocked):
  `python3 -m unittest discover -s strategies/fade_v2 -t .`
  (27 tests green).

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

* `eligibility.py` — universe (vaults + leaderboard selection),
  5m-candle paging, dir-based fill signing, dual-gate screening,
  Spearman helper.
* `book.py` — inverted-mirror simulation, copied-and-adapted from
  batch 57 with dir-based parsing + the partial-close tracking fix.
* `run_backtest.py` — end-to-end run: fetch → screen → validation
  → book → verdict.
* `test_fade_v2.py` — 27 unit tests, all HTTP mocked (includes
  regression tests for the sign fix and the partial-close fix).
* `BACKTEST.md` — the real numbers. `CALIBRATION.md` — every
  threshold and why. `results.json` — machine-readable run output.
