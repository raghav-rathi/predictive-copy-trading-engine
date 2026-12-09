# CALIBRATION — flow_gate_v2

## Definitions (fixed a priori, nothing tuned to PnL)

* **Universe**: the 15 public vault wallets in
  `strategies/markout_universe/vault_targets.json` — the same
  list the live paper tracker and the markout scorer use.
* **Signed net flow** per coin per UTC day: sum over all 15
  wallets of `sign * px * sz`, sign from `dir` first ("Open
  Long" / "Close Short" = buy +1; "Open Short" / "Close Long"
  = sell −1; flip dirs "Long > Short" = −1, "Short > Long" =
  +1), falling back to Hyperliquid `side` ("B" = buy, "A" =
  sell). This is the batch-58-corrected convention. Imported
  from batch 59 (`wallet_flow_gate.flow`), not re-implemented.
* **Weekly flow** W(D): rolling 7-day sum of daily flows
  ending on day D.
* **Weekly flow z** z(D) = (W(D−1) − mean(W[D−31:D−1])) /
  std(W[D−31:D−1]), sample std (ddof=1). Exact mirror of batch
  59's daily `flow_z` with the weekly aggregate in place of
  the daily flow. NaN for the first 31 days of the window
  (first non-NaN day: 2026-04-20 for all coins) and where the
  trailing std is 0. No lookahead: z(D) uses only flows
  through day D−1 (proven by test — perturbing a later day's
  flow leaves z(D) unchanged for D on or before that day).
* **Gate**: longs pass only when z > 0, shorts only when
  z < 0; z == 0 and z NaN veto. Exits are NEVER gated.
* **Window**: t in [1773525600000, 1796824800000) =
  2026-03-14 22:00 UTC → 2026-12-09 14:00 UTC exclusive
  (BTC/ETH 6,472 bars, HYPE 6,470).
* **Cost models**: taker 11bp round trip (0.045% fee + 0.01%
  slippage per side); maker-with-haircut 9bp (0.015% maker
  fee + 0.03% adverse-selection haircut per side). $10k/coin
  sizing, same house harness as batch 59.

## Flow data provenance

* Daily flows Mar 14 → Dec 8: batch 59's cached
  `strategies/wallet_flow_gate/daily_flows.json` (read-only,
  186,927 fills). Its Dec 8 row is partial (00:00–14:00
  only) and is REPLACED by the freshly fetched full day.
* Increment [Dec 8 00:00, Dec 9 14:00): fresh
  `userFillsByTime` fetch, 10-day chunks, 0.5s pacing,
  3-attempt retry via `markout_scorer.fetch.api_post`. Dec 9
  is partial (00:00–14:00); it affects no gate in this
  window (z(Dec 9) uses the week ending Dec 8).
* Final increment: 918 fills (256 tracked, 0 unsigned, 662
  untracked coins). Per wallet: pakhom 446, AIQuantPulse 222,
  Queen [Bee] 158, Ultron 65, Apex Strategy 15,
  winning-fortunes 11, Aaroh 1, rest 0. No errors, no
  truncations, no timeouts.
* **Transport note**: urllib through the egress proxy fails
  large responses with `IncompleteRead` at varying byte
  counts (probed repeatedly 2026-12-09). The runner retries
  once via urllib, then falls back to curl
  (`fetch_fills_paged_curl`), which returned the identical
  payloads complete in <1s. Two defects found and fixed in
  this run: (a) a 429 error object used to parse as "0 fills,
  success" — now `curl -f` fails on HTTP errors and
  non-list responses are recorded as failed chunks
  (regression-tested); (b) Ultron's bursty trading (0 fills
  for 30h, then 41 fills in 2h) is genuine — verified
  against curl for the same ranges.

## What is NOT modelled

* The gate sees only the 15 vault wallets' aggregate flow,
  not the full Hyperliquid book. A coin-day with no fills
  from these wallets is a real zero.
* Weekly aggregation smooths over intra-week reversals by
  construction — that is the hypothesis being tested, not a
  bug: the question is whether the slower aggregate carries
  signal the daily version lacked. It does not.
* Funding OFF, same as every batch record.
