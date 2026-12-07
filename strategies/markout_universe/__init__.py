"""Markout universe — expand the wallet universe and re-test persistence.

Ledger experiment #2, batch 58. Batch 57's ``markout_scorer`` was
INCONCLUSIVE on a 15-vault sample: only n=10 wallets qualified,
10min rho=0.309 (marginal pass), 15min rho=0.261 (fail), 60s
unevaluable (1m candle retention ~3.5 days). This unit expands the
universe to all public vault leaders (``vault_targets.json`` in
this package) PLUS
the top leaderboard wallets by 30-day volume (the leaderboard is a
public static JSON file, NOT an ``/info`` request type — see
``fetch.LEADERBOARD_URL``), and re-tests persistence over two
adjacent 10-day windows shifted one day forward:

    W1 2026-11-17 14:00 -> 2026-11-27 14:00 UTC
    W2 2026-11-27 14:00 -> 2026-12-07 14:00 UTC

Horizons 10min / 15min / 60min, all from paged 5m candles (5m
retention ~17 days covers W2 fully and W1 from ~Nov 20; coverage
counts are reported with every number). The 5m-derived 10min
markouts are validated against 1m-derived markouts on the overlap
where 1m candles exist (~last 3.5 days). No 10s horizon is
attempted — public REST cannot resolve it (batch 57 established
this); the 60s gate itself remains unevaluable for W1.

Reuse: fill fetching, candle paging and markout math come from
``strategies.markout_scorer`` by import; this package adds the
universe build, time-paged fills, the 3600s horizon, and the
5m-vs-1m proxy validation.
"""

from strategies.markout_universe import fetch, score

__all__ = ["fetch", "score"]
