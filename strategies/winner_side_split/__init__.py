"""Winner side split (batch 64): long/short decomposition of dow+hammer.

Partitions the pooled winners' closed trades by side and by
(slug, side), plus leave-one-side-out books, to test whether
the edge is two-sided or one direction carrying the other.
Gate pre-registered in CALIBRATION.md. Diagnostic only —
subsets of one trade set, never double-counted. Paper only."""

from strategies.winner_side_split import side_split

__all__ = ["side_split"]
