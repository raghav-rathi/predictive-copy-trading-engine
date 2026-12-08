# wallet_flow_gate — Calibration notes

## Fixed a priori (nothing tuned to PnL)

* **Universe**: the 15 vault wallets in
  `strategies/markout_universe/vault_targets.json` — the same list
  the live paper tracker and markout scorer use. No wallet was added
  or dropped based on results.
* **Signed net flow**: sum over all wallets of `sign * px * sz` per
  coin per UTC day. Sign from
  `strategies.slow_copy_book.eligibility.side_sign` — `dir` first
  ("Open Long" / "Close Short" = buy +1; "Open Short" / "Close Long"
  = sell −1), fallback to Hyperliquid `side` ("B" = bid/buy +1,
  "A" = ask/sell −1). This is the batch-58-corrected convention
  (side "A" is the ASK side — the taker sold). Do NOT use
  `fade_loser_book.eligibility.parse_fill`: its docstring and sign
  are backwards (it signs "A" as a buy) and that bug inverted batch
  57's fade book. Flip dirs are handled explicitly: "Long > Short"
  = −1, "Short > Long" = +1 (net position-change direction);
  `side_sign` mis-signs "Short > Long" because it checks "Long"
  first. Flip fills are rare (1 in ~400 probed) but real.
* **z-score**: `z(D) = (F(D-1) − mean(F[D-31:D-2])) / std(F[D-31:D-2])`
  (sample std, ddof=1) — the last completed day's flow against the
  trailing 30 days BEFORE it. The value day is excluded from its
  own trailing window (an earlier draft included it; caught by the
  hand-computed unit test and fixed before the live run). First
  valid z is day 32 of the window (2026-04-14); before that z is
  NaN and the gate vetoes. Zero trailing std → NaN, never 0.
* **Gate threshold**: 0, symmetric. Long needs z > 0, short needs
  z < 0. No threshold, window, or per-coin variation was tried.
* **Cost models**: taker 11bp round trip (0.045% fee + 0.01%
  slippage per side — the house standard); maker-with-haircut 9bp
  round trip (0.015% maker fee + 0.03% adverse-selection haircut
  per side, ledger experiment #5 model).
* **Timing / lookahead**: z for date D uses only flows through day
  D−1, so it is known at any hour of day D — including for hammer
  signals that fire mid-day. The harness executes a signal from bar
  i−1 at bar i's open, after the signal bar has closed. Exits are
  never gated; open positions keep their risk exits.
* **A day with no fills for a coin is 0.0 net flow**, not missing:
  the 15-wallet aggregate is active every day of the window
  (verified: 270 days, no gaps in `daily_flows.json`).

## What was checked, and what was not

* Fetch integrity: 186,927 fills, 0 errors, 0 truncated chunks
  (AIQuantPulse needed 32 subdivisions — the 2,000-fill cap logic
  worked), no wallet timed out, 0 fills with unreadable direction.
  Fills are deduplicated by `tid`.
* The gate vetoes ~half the entries (dow 122/231 signals, hammer
  74/135 signals). 40 of those are warmup (NaN-z) vetoes; the rest
  are sign vetoes. Decomposition (taker costs, computed after the
  run by re-running with NaN-z bars passing): dow's −$6,454 delta
  splits into −$3,142 from warmup vetoes and −$3,312 from sign
  vetoes; hammer's −$1,647 splits into −$629 warmup and −$1,019
  sign. So the warmup period (Mar 14–Apr 13) happened to be a
  strong stretch for dow and its vetoes cost real money — but the
  verdict does NOT depend on them: with warmup passing, gated dow
  is still only +$2,854 vs ungated +$6,166, and gated hammer
  +$2,486 vs +$3,505. The sign vetoes alone lose money on both
  strategies. The gate fails on its own terms, not on a warmup
  artifact.
* Concentration: AIQuantPulse is 29.4% of tracked fills; the flow
  is effectively a 15-wallet aggregate dominated by its most
  active members. A per-wallet or markout-weighted flow was NOT
  tried — that is a different experiment, not a calibration tweak,
  and would need its own a priori design.
* NOT tried, deliberately: any threshold other than 0, any window
  other than 30 days, any asymmetric or per-coin rule, gating exits,
  or using the signal day's own (partial) flow. Each would be
  fitting 347 trades after seeing the result.

## Failure mode to remember

The gate's damage on `day_of_week_effect` is the textbook
filter-failure the ledger warns about: a filter that trims
frequency without fixing losing entries — worse, it removed the
winning legs. Dow's edge is concentrated in a few legs per week;
vetoing ~half the legs at random-ish (flow-z) removes ~half the
edge and then some (PF 1.56 → 0.95 means the kept legs are
worse than the vetoed ones). A gate needs to be right about WHICH
entries lose, not just cut half of them.
