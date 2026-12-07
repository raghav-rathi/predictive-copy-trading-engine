"""Slow-copy paper book v2: copy only slow, skilled leaders — as a
maker — and log the follower gap itself as the primary metric.

Ledger experiment #3 (repo-root AGENTS.md), batch 58. See README.md
for the mechanism, CALIBRATION.md for every threshold, and
BACKTEST.md for the real numbers from this run.
"""

from strategies.slow_copy_v2.eligibility import screen_wallet_v2
from strategies.slow_copy_v2.book import simulate
from strategies.slow_copy_v2.gap_ledger import summarize, gate_verdict

__all__ = ["screen_wallet_v2", "simulate", "summarize", "gate_verdict"]
