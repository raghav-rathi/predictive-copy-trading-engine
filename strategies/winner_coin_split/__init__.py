"""Winner coin split (batch 63): per-coin decomposition of dow+hammer.

Partitions the pooled winners' closed trades by coin and by
(slug, coin), plus leave-one-coin-out books, to test whether the
edge is broad-based or single-coin concentration. Gate
pre-registered in CALIBRATION.md. Diagnostic only — subsets of one
trade set, never double-counted. Paper only."""

from strategies.winner_coin_split import coin_split

__all__ = ["coin_split"]
