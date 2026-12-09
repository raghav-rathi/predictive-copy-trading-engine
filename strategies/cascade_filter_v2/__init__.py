"""Cascade filter v2: registration + re-exports.

The registered spec is the refined dir3 overlay on
day_of_week_effect (the default ``underlying`` / ``variant`` of
signals.add_signals). run_cascade_filter_v2.py tests all three
variants on BOTH registry winners, each under its own RiskConfig
with the maker-haircut cost model (see risk.py).
"""

from strategies.base import StrategySpec
from strategies.cascade_filter_v2 import indicators, markouts, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Cascade Filter v2 (Directional 3-Bar Stand-Aside)",
        slug="cascade_filter_v2",
        description=(
            "Refinement of batch 57's blanket 6-bar cascade "
            "stand-aside (ledger research review finding #6, "
            "2026-12-06): stand aside only 3 bars, and only when "
            "the cascade is AGAINST the entry (longs veto on a "
            "down-cascade, shorts on an up-cascade); a cascade "
            "with the entry is left alone as possible momentum. "
            "Also measures adverse selection avoided: the 6-bar "
            "post-entry markout of entries taken vs entries "
            "stood aside, in bp/trade. Tested on "
            "day_of_week_effect and hammer under the "
            "maker-with-adverse-selection-haircut model (9bp RT)."
        ),
        source_name="Repo ledger research review 2026-12-06 finding #6; batch-57 cascade_standaside results; Albers et al., arXiv 2502.18625 (maker adverse selection)",
        source_url="https://arxiv.org/abs/2502.18625",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "markouts", "SPEC"]
