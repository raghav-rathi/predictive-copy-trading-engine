# fade_loser_book — Fade-the-Loser Paper Book

Ledger experiment #4 (batch 57). Fade ONLY wallets that are BOTH
bottom-decile markout AND net-PnL-negative over 90 days, at half size.
If nobody passes both gates, there is no book — that outcome is itself
the result.

## Mechanism

For each fade-eligible wallet, take the OPPOSITE side of the leader's
fills inside the simulation window (2026-11-16 14:00 → 2026-12-06 14:00
UTC):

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

A leader close of fraction `close_sz / |position|` closes the same
fraction of the fade lots (FIFO), so a full leader close closes the
fade lots exactly — no dust left over from the slippage-cap price gap.
Closes of pre-window positions (seeded from each fill's
`startPosition`) correctly produce no fade exit: there is no fade lot
to close.

## The dual gate — why BOTH conditions

A wallet is fade-eligible iff, over the 90 days 2026-09-07 →
2026-12-06 14:00 UTC:

* **(a)** its notional-weighted markout is in the **bottom decile** of
  the scored universe, AND
* **(b)** its **net PnL is negative after fees** (Σ closedPnl − Σ fees),

plus feasibility floors: **≥ 50 fills** in the window and **median
round-trip hold ≥ 1h** (fading sub-1h noise is uncopyable from this
machine: delay + missed runaways + double fees exceed the edge).

The dual gate matters because the two conditions measure different
things, and either alone misleads:

* **PnL-negative but markout-positive = the overtrader trap.** A
  wallet can have good entries (price moves its way right after it
  trades) and still lose money — terrible exits, overtrading, fees.
  Fading THAT wallet loses: you are fading good entries and then
  eating the same bad exits in reverse. This run found the trap in
  the flesh: Black Ops (−$349,657 net, markout **+0.00164**, the most
  positive in the universe) and Ultron (−$246,284 net, markout
  +0.00138) are the two biggest losers in the universe — and both
  have *positive* markouts. Fading either on PnL alone would mean
  fading good entries.
* **Markout-negative but PnL-positive = good exits save bad entries.**
  AIQuantPulse has the second-worst markout (−0.00127) and still made
  +$30,737; 69 Jump Street has the worst markout (−0.00295) and made
  +$12,312. Fading either on markout alone would mean fading a
  wallet whose exits more than compensate.

Only a wallet that is bad at entries AND bad overall — bottom-decile
markout AND net-negative — is a fade candidate. In this run no wallet
qualified (see BACKTEST.md), so no fade book exists to judge yet.

## Markout horizon — read this before trusting gate (a)

The spec calls for a **60s** notional-weighted markout from 1m
candles. Hyperliquid serves 1m candles only ~3.5 days back (5000-bar
cap; verified 2026-12-06: earliest 1m bar 2026-12-03 02:19 UTC), so a
90-day 60s markout is **not computable from this API today**. Gate (a)
as run uses a **1h-bar-close markout proxy**: signed, notional
weighted, price = close of the 1h bar containing the fill (effective
horizon 0–60 min, mean ~30 min), built from the local 1h candle
cache.

The proxy was validated against TRUE 60s markouts on the recent
window where 1m candles exist — and it **did not validate**:
Spearman ρ = −0.15 over 11 scored wallets (see BACKTEST.md). The
proxy and the 60s markout rank wallets differently. Gate (a) in this
run is therefore a **1h-horizon gate, not a 60s gate**, and the
no-eligible-wallet result is conditional on that proxy. Re-run with a
true 60s markout (1m candle archive, or live collection going
forward) before treating the dual-gate verdict as final.

## Data & completeness

* Live Hyperliquid info API, `userFillsByTime` in 15-day chunks
  (polite ~0.5s between calls, retry up to 3×). Plain `userFills`
  caps at the most recent 2000 fills and truncates high-frequency
  wallets (winning-fortunes' most recent 2000 only reach back to
  2026-09-22); time paging recovers the full window — 84,842 fills
  across the 15 wallets, AIQuantPulse alone contributing 29,437.
  Any chunk returning exactly 2000 fills is subdivided recursively.
  Cross-check: every plain-`userFills` fill inside the window
  appears in the paged set — **0 missing for all 15 wallets**.
* Wallet list copied verbatim from
  `/home/hatch/workspace/copy-trading/paper_targets.json`.
* Markouts scored on BTC/ETH/HYPE fills only (the coins with candle
  coverage); PnL, trade count and hold time use all fills.
* Run: `python3 -m strategies.fade_loser_book.run_backtest
  [--cache-dir DIR]` from the repo root. Tests (no network, all HTTP
  mocked): `python3 -m unittest discover -s
  strategies/fade_loser_book -t .`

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

## Files

* `eligibility.py` — fetch (time-paged), PnL, FIFO round trips /
  median hold, markout helpers, dual-gate screening.
* `book.py` — inverted-mirror simulation (entry touch rule, exits,
  half-size, maker fees).
* `run_backtest.py` — end-to-end run: fetch → screen → proxy
  validation → book → verdict.
* `test_fade_loser_book.py` — 28 unit tests, all HTTP mocked.
* `BACKTEST.md` — the real numbers. `CALIBRATION.md` — every
  threshold and why. `results.json` — machine-readable run output.
