"""Batch planning: rank candidate strategies and pick the day's volume.

The scoring rules encode hard lessons from this repo's batch history
(batches 11-56 on Hyperliquid 1h BTC/ETH/HYPE):

- Oscillator / crossover / churn families flip on nearly every bar. Their
  entries are often roughly break-even gross, but at 0.045% fee + 0.01%
  slippage per side the fee drag turns them into the run's biggest
  losers (batch 54: obv_system + relative_vigor = -$46k on 8,233 trades;
  batches 54, 55 and 56 all lost ONLY after fees). Families that keep
  showing fee-only losses are penalized per occurrence.
- The only genuine winners so far came from calendar effects
  (day_of_week_effect, batch 49, PF 1.48), candlestick reversal patterns
  (hammer, batch 52, PF 1.60) and funding/carry structures — those
  families get a boost.
- A mechanism that already shipped under the same (or a near-identical)
  slug is a rerun, not research: it is penalized, and an exact slug that
  already appears in the ledger or the repo is hard-excluded.
"""

from __future__ import annotations

import re

# Families whose shipped strategies churn: high trade counts, fee-only or
# outright losses batch after batch.
CHURN_FAMILIES = {
    "oscillator",
    "oscillator_cross",
    "crossover",
    "ma_crossover",
    "smoothed_crossover",
    "churn",
    "always_in",
    "zero_cross",
}

# Families that produced the run's only genuine winners.
WINNER_FAMILIES = {
    "calendar",
    "calendar_effect",
    "seasonality",
    "candlestick",
    "candlestick_reversal",
    "funding",
    "funding_carry",
    "carry",
}

# Keyword hints used to infer a family from a bare strategy slug when the
# ledger only records names (winners/losers fields).
_FAMILY_HINTS = (
    ("calendar", ("day_of_week", "turn_of_month", "weekend", "seasonality")),
    ("candlestick_reversal", ("hammer", "morning_star", "evening_star",
                              "engulfing", "three_black_crows", "doji")),
    ("funding_carry", ("funding", "carry")),
    ("oscillator", ("rsi", "stochastic", "cci", "oscillator", "kst",
                    "detrended", "vigor", "obv", "williams_r", "mfi",
                    "tsi", "pmo", "fisher", "cyber_cycle")),
    ("crossover", ("cross", "ribbon", "ema_", "sma_", "alma", "hma",
                   "tema", "ribbon")),
)


def _norm_family(family) -> str:
    return re.sub(r"[\s\-]+", "_", str(family or "").strip().lower())


def infer_family(slug: str) -> str:
    """Best-effort family inference from a strategy slug."""
    name = str(slug).lower()
    for family, hints in _FAMILY_HINTS:
        if any(hint in name for hint in hints):
            return family
    return "other"


def _split_names(field) -> list[str]:
    if not field:
        return []
    names = []
    for entry in str(field).split(","):
        match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9_\-]*)", entry)
        if match:
            names.append(match.group(1))
    return names


def _family_history(records: list[dict]) -> dict[str, dict[str, int]]:
    """Tally per-family wins, losses and fee-only losses from the ledger.

    A batch counts as a fee-only loss for every family in its losers list
    when the batch as a whole lost money net but was profitable gross
    (net < 0 < gross): the entries worked, the fees did the killing.
    """
    history: dict[str, dict[str, int]] = {}

    def bump(family: str, key: str) -> None:
        history.setdefault(
            family, {"wins": 0, "losses": 0, "fee_only_losses": 0}
        )[key] += 1

    for record in records:
        net = float(record.get("net_usd", 0) or 0)
        gross = float(record.get("gross_usd", 0) or 0)
        fee_only = net < 0 < gross
        for name in _split_names(record.get("winners")):
            bump(infer_family(name), "wins")
        for name in _split_names(record.get("losers")):
            family = infer_family(name)
            bump(family, "losses")
            if fee_only:
                bump(family, "fee_only_losses")
    return history


def _shipped_slugs(records: list[dict]) -> set[str]:
    """Every strategy name that appears anywhere in the ledger."""
    slugs: set[str] = set()
    for record in records:
        slugs.update(_split_names(record.get("winners")))
        slugs.update(_split_names(record.get("losers")))
    return slugs


def _near_duplicate(slug: str, shipped: set[str]) -> str | None:
    """Return a shipped slug that `slug` is a trivial variant of, if any."""
    base = re.sub(r"(_v\d+|_2|_ii|_new|_alt)$", "", slug)
    for other in shipped:
        if other == slug:
            continue
        other_base = re.sub(r"(_v\d+|_2|_ii|_new|_alt)$", "", other)
        if base == other_base or slug.startswith(other + "_") or other.startswith(slug + "_"):
            return other
    return None


def plan_next(records: list[dict], candidates: list[dict],
              existing_slugs=None) -> list[dict]:
    """Rank candidate strategies for the next batch.

    ``candidates`` is a list of dicts with ``slug``, ``family`` and
    ``mechanism`` keys. Candidates whose slug already appears in the
    ledger or in ``existing_slugs`` are hard-excluded. The rest are scored:

    - churn/crossover/oscillator families lose points for every prior
      fee-only loss recorded against the family, plus a flat penalty if
      the family is a known churn family with net losses in the ledger;
    - calendar / candlestick-reversal / funding-carry families gain
      points, more when the ledger confirms a genuine winner in the
      family;
    - a mechanism already shipped under a near-identical slug loses
      points.

    Returns the surviving candidates sorted by score (best first), each
    as a dict with ``slug``, ``family``, ``mechanism``, ``score`` and a
    one-line ``reason``.
    """
    shipped = _shipped_slugs(records)
    excluded = shipped | {str(s) for s in (existing_slugs or set())}
    history = _family_history(records)

    ranked = []
    for candidate in candidates:
        slug = str(candidate.get("slug", "")).strip()
        if not slug or slug in excluded:
            continue
        family = _norm_family(candidate.get("family")) or infer_family(slug)
        fam = history.get(family, {"wins": 0, "losses": 0, "fee_only_losses": 0})

        score = 0
        reasons: list[str] = []

        if fam["fee_only_losses"]:
            penalty = 2 * fam["fee_only_losses"]
            score -= penalty
            reasons.append(
                f"{family} family has {fam['fee_only_losses']} fee-only "
                f"loss(es) in the ledger (-{penalty})"
            )
        if family in CHURN_FAMILIES and fam["losses"] > fam["wins"]:
            score -= 3
            reasons.append(
                f"churn-prone family, {fam['losses']} losses vs "
                f"{fam['wins']} wins on record (-3)"
            )
        if family in WINNER_FAMILIES:
            score += 3
            reasons.append("family produced a genuine winner before (+3)")
            if fam["wins"]:
                score += 2
                reasons.append(
                    f"ledger confirms {fam['wins']} winner(s) in this family (+2)"
                )
        if fam["wins"] and family not in WINNER_FAMILIES:
            score += 1
            reasons.append("family has a prior winner in the ledger (+1)")
        if fam["losses"] and not fam["wins"] and family not in CHURN_FAMILIES:
            score -= 1
            reasons.append("family has only losses on record (-1)")

        near = _near_duplicate(slug, shipped)
        if near:
            score -= 4
            reasons.append(f"near-duplicate of shipped '{near}' (-4)")

        if not reasons:
            reasons.append("no strong prior either way; fresh mechanism")
        ranked.append({
            "slug": slug,
            "family": family,
            "mechanism": candidate.get("mechanism", ""),
            "score": score,
            "reason": "; ".join(reasons),
        })

    ranked.sort(key=lambda item: (-item["score"], item["slug"]))
    return ranked


def pick_volume(recent_counts, low: int = 25, high: int = 90,
                min_gap: int = 12) -> int:
    """Pick today's commit target under the varied-volume rule.

    The target must sit in [low, high] and differ from each of the last
    three days' counts by at least ``min_gap``, so the daily volume reads
    like a natural work rhythm instead of a fixed automated count. If no
    value satisfies every gap (a pathological history), the value that
    maximizes the minimum distance to the recent counts wins.
    """
    recent = [int(c) for c in list(recent_counts)[-3:]]

    def min_diff(value: int) -> int:
        return min((abs(value - c) for c in recent), default=999)

    for value in range(low, high + 1):
        if min_diff(value) >= min_gap:
            return value
    return max(range(low, high + 1), key=lambda v: (min_diff(v), -v))
