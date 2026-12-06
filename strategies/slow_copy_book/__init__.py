"""Slow-copy paper book: copy only slow, skilled leaders, as a maker.

Ledger experiment #3 (repo-root AGENTS.md): ~97% of lead traders are
profitable on their own accounts but only ~44% of followers profit —
delay, slippage caps cancelling runaway winners, and double taker fees
are the gap. This strategy copies ONLY wallets with median hold >= ~4h,
mirrors exits exactly, executes as a maker (ALO), and logs the
follower gap itself as the primary metric.

Modules
-------
eligibility.py
    Wallet screening: notional-weighted 60s/10min markouts, max
    drawdown, median hold, trade count, coin concentration.
book.py
    Copy simulation: ALO fill rule against the next 1h bar, 0.1%
    slippage cap, fixed $1,000 notional per copied trade.
gap_ledger.py
    Per-trade leader-edge vs follower-net ledger and the gate.
run_backtest.py
    Live-fetch runner (the only module that touches the network).
"""

from strategies.slow_copy_book.eligibility import screen_wallet
from strategies.slow_copy_book.book import simulate
from strategies.slow_copy_book.gap_ledger import summarize, gate_verdict

__all__ = ["screen_wallet", "simulate", "summarize", "gate_verdict"]
