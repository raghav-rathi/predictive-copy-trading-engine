# Markout Universe — Calibration

## Windows

Two adjacent 10-day windows ending 2026-12-07 14:00 UTC (one day
later than batch 57's windows):

| Window | Start (UTC) | End (UTC) | Start ms | End ms |
|---|---|---|---|---|
| W1 | 2026-11-17 14:00 | 2026-11-27 14:00 | 1794924000000 | 1795788000000 |
| W2 | 2026-11-27 14:00 | 2026-12-07 14:00 | 1795788000000 | 1796652000000 |

Ms constants verified against `date -d` (UTC) and pinned by a
unit test. Fills are filtered client-side: `start_ms <= time <
end_ms`.

## Universe construction

- **Vaults (15):** `strategies/markout_universe/vault_targets.json`
  (in-repo copy of the live paper tracker's list; same source batch
  57 used, 15 entries load).
- **Leaderboard (top 80 by 30-day volume):** the Hyperliquid
  leaderboard is NOT an `/info` request type — posting
  `{"type": "leaderboard"}` returns HTTP 422. The app loads a
  public static JSON file,
  `GET https://stats-data.hyperliquid.xyz/Mainnet/leaderboard`
  (~39 MB, 47,514 rows on 2026-12-07). Each row: `ethAddress`,
  `accountValue` (string), `displayName` (usually null),
  `windowPerformances` as `[period, {pnl, roi, vlm}]` pairs for
  `day` / `week` / `month` / `allTime` (numbers as strings).
  Wallets are ranked by `month` `vlm` (volume, not PnL — PnL
  selects for leverage and luck), deduplicated against the vault
  set. Label is `displayName` when present, else
  `LB#<rank> 0x<first 8 hex>`.
- The 25-minute live-fetch timebox is the binding constraint:
  only 56 of 95 wallets were attempted. Hyperactive leaderboard
  wallets carry 10k–37k fills per 20 days and cost 30–90 s each
  (subdivision); the timebox, not the universe size, sets the
  attempted count.

## Markout horizons and price grids

| Horizon | Price source | Markout price definition |
|---|---|---|
| 10min (600s) | 5m candles | close of the 5m candle containing t + 600s |
| 15min (900s) | 5m candles | close of the 5m candle containing t + 900s |
| 60min (3600s) | 5m candles | close of the 5m candle containing t + 3600s |

All three horizons read the same paged 5m `CandleCache` (reused
from `markout_scorer`), so the horizons are directly comparable.
The price is the candle *close*, i.e. the price at the end of the
bucket containing t + Δ — the same convention at every grid. A
fill contributes to a horizon only when a candle covers t + Δ;
coverage counts (`n`) are reported with every number. Signed
markout (Zhai definition): `side_sign * (mid(t + Δ) - px) / px *
10_000`, notional-weighted per wallet per window.

## Candle retention and paging (probed 2026-12-07)

`candleSnapshot` serves only the most recent ~5,000 candles per
interval; older ranges return `[]`, not an error. Measured
servable starts in this run:

| Interval | Servable from | Consequence |
|---|---|---|
| 1m | 2026-12-04 05:06 UTC | covers only the last ~3 days of W2; zero W1 coverage |
| 5m | 2026-11-20 14:26 UTC | W1 coverage from Nov 20 only — W1 10min markouts scored 41,151 of 126,621 fills (32.5%); W2 scored 379,936 of 379,938 (~100%) |

`CandleCache` fetches per coin in chunks of at most 4,900 candles
and clamps the fetch range to the servable window. 5m candles over
the 20-day range need 2 chunks per coin (5,760 bars); 236 coins
traded in the windows, so candle fetching is a large share of the
run time (~19 min scoring/validation after the 25 min fetch).

Candle fetch errors in this run (5m): coins `#382741`,
`#382740`, `#392731`, `#392730` returned HTTP 500 on every
attempt — fills in those coins are unscored (they contribute to
fill counts and PnL but never to a markout). 1m cache: no errors.

## The 10-second and 60-second limitations

Zhai's headline horizon is 10s. Public REST cannot resolve it:
the finest public price grid is 1m candles. The 60s gate is
unevaluable for W1 for the same retention reason (1m candles do
not reach W1). This unit therefore tests persistence at 10min /
15min / 60min and applies the rho > 0.3 gate at 10min (closest
evaluable horizon), stating the substitution plainly. No 10s or
60s number is reported from live data.

## Proxy validation method

On the overlap where 1m candles exist (W2 fills from ~Dec 4
05:06 UTC), the same fills are scored under the 5m grid and the
1m grid at each horizon, restricted to fills BOTH grids can price
(so the two wallet markouts are computed over the exact same fill
set). Agreement is reported two ways: wallet-level Spearman
(per-wallet notional-weighted markouts under each grid) and
fill-level Spearman (per-fill signed markouts). Results:
600s wallet 0.771 / fill 0.853 (n=38 wallets, 340,292 fills);
900s 0.965 / 0.904; 3600s 0.980 / 0.976. The 5m grid is a
validated ranking proxy; per-wallet values can still disagree
sharply at 10min (see BACKTEST.md).

## Fill fetching: `userFillsByTime` and its caps

- `userFillsByTime` returns at most ~2,000 fills per call. A
  chunk hitting the cap is subdivided recursively (halved) until
  every sub-chunk returns < 2,000 or the chunk is 60 s wide.
  Fills are deduplicated by `tid`.
- **Known flaw found in this run — shared chunk budget.** The
  per-wallet chunk budget (64) is shared across both windows and
  subdivision is depth-first, so W1's subdivision can exhaust the
  budget before W2 is ever fetched. Four wallets (LB#11, LB#15,
  LB#23, LB#31) recovered 20k–31k fills in W1 and 0 in W2
  because of this; a direct probe confirmed rank-11's W2 query
  returns fills, so those W2 zeros are fetch artifacts, not real
  inactivity. The other four truncated wallets (LB#30, LB#36,
  LB#39, NMTD) had genuine W1=0 and partial W2 recovery (2–6
  sub-ranges dropped inside W2). Fix for a future run:
  per-window chunk budgets (or a higher cap), and record the
  truncated *ranges* in results, not just the wallet labels.
- **Zero-fill leaderboard wallets are real, not a fetch failure.**
  Direct probe: LB#2 and LB#3 return 0 fills for the whole W1
  range (no cap involved at 0 rows). Top-by-volume rows include
  spot-only / vault-contract / inactive addresses.
- **Single-window activity is real.** 28 of 56 attempted wallets
  traded in exactly one window. The leaderboard top-80 by month
  volume is dominated by wallets whose activity concentrates in
  one 10-day window — that, plus the timebox, is why the
  qualifying set only grew 10 -> 15.

## Minimum-fill thresholds

- A wallet qualifies for the persistence test only with **>= 10
  fills in EACH window** and a computable markout at that horizon
  in both windows.
- The gate needs **>= 8 qualifying wallets**; fewer is
  INCONCLUSIVE (rho and n still reported, no pass/fail claimed).
- Gate: **Spearman rho > 0.3** at the 10min horizon (60s
  unevaluable — see above).

## Fee / PnL / drawdown approximations

- **Net PnL** per wallet per window = Σ (`closedPnl` − `fee`)
  over fills in the window, straight from Hyperliquid fill
  fields. `closedPnl` is 0 on opens, so opens contribute only
  their fee. No funding payments are modelled (fills carry no
  funding field).
- **Max drawdown** = worst peak-to-trough decline of the
  cumulative net-PnL curve ordered by fill time. Fills-only:
  open positions are NOT marked to market — they contribute
  nothing until closed. Treat the reported DD as a lower bound
  on the true drawdown, and note that a wallet whose cumulative
  curve never rises reports max DD = |net PnL| by construction
  (e.g. Black Ops, Ultron in this run).
- **No parameter tuning to PnL.** Windows, horizons, and
  thresholds were fixed before the run; nothing was adjusted
  after seeing the numbers.

## Fetch politeness and timebox

~0.5s between API calls (via `markout_scorer.api_post`); up to 3
attempts on 429 / 5xx / connection drops with exponential
backoff (2s, 4s), then the failure is recorded and the run
continues. Live-fetch timebox 25 minutes
(`--timebox-minutes`); this run hit it (56/95 attempted) and
reported the achieved sample honestly. Scoring and validation
after the fetch are NOT timeboxed (this run: ~19 min more).

## Pandas / numpy robustness

This package uses **no pandas at all** — stdlib + numpy (via the
`markout_scorer` imports) only — so there is nothing
pandas-version-sensitive in it. CI installs pandas 3.1.2 /
numpy 2.5.5, local is 2.1.4 / 1.26.4; the code paths exercised
here (numpy `corrcoef`, `argsort`) behave identically on both.
