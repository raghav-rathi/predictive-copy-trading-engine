# forward_paper_v10 — backtest / OOS ledger (batch 68)

Window: bars t in [1797429600000, 1797516000000), 24 bars/book,
144 total. Fills added: 3 closed dow round trips (BTC, ETH,
HYPE — one each; hammer silent, 0 open, MTM $0). Watermarks
advanced to 1797512400000 in all 6 books. Day PnL: -$334.06
(cumulative moved -$29.05 -> -$363.11).

Cumulative OOS: 9 closed trades, net -$363.11, gross -$325.29,
fees $37.82 (9bp maker-haircut RT), win rate 22.2%. Per-book
equity: dow BTC $9,814.24 / ETH $9,944.95 / HYPE $10,003.42;
hammer BTC/ETH $10,000.00, HYPE $9,874.28.

Verdict: harness PASS (idempotent, watermark monotonic, v9 seed
md5 unchanged); evidence turned materially negative — the same
3 dow closes appear in the batch-68 pooled re-run (-$382.39 at
backtest sizing vs -$334.06 at forward $10k/book sizing; sizing
differs, direction agrees). n=9 licenses no kill decision, but
the forward book no longer supports "roughly breakeven OOS".
No sizing up; forward paper remains arbiter.
