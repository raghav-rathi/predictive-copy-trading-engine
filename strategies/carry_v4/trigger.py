"""Regime trigger for carry_v4 (batch 60, ledger experiment #1).

Batch 57's carry_v2 (2.05% APR) and batch 59's carry_v3 (2.30% APR)
both failed the 4.5% gate because the REGIME, not the gate, is the
shortfall: the strict-gate carry sat flat 76.5% of its window in a
compressed-funding regime. This unit stops re-running stricter
gates on the same regime and tests the trigger that the independent
Dec 4, 2026 measurement (https://www.lzwjava.com/
funding-carry-trade-analysis-en) says flips the trade: HYPE's
30-day mean funding was 8.5% -> net 6.2% maker-only, and the
mania/cascade regimes that clear the gate are the ones where the
trailing-30d mean funding runs above 25% APR-equivalent with more
than 80% of hours positive — a few weeks a year.

Trigger (evaluated DAILY, at the 00:00 UTC bar, on trailing-720h
stats through that bar):

* STANDARD deployment (short perp + long spot): trailing-30d mean
  funding > 25% APR-equivalent (2.8539e-05/hr) AND > 80% of the
  trailing 720 hours strictly positive. The short perp earns the
  funding; the long spot hedges delta.
* REVERSE deployment (long perp + short spot): trailing-30d mean
  funding < -25% APR-equivalent AND > 80% of the trailing 720
  hours strictly negative. Funding is negative, so shorts PAY
  longs: the long perp earns -rate. The reverse leg requires
  shorting spot, whose borrow cost is NOT modelled — reverse
  results are reported as an UPPER BOUND and never gate-eligible.
* Otherwise flat: no deployment, no funding collected, no fees.

Direction is per coin, decided by the sign of its own trailing-30d
mean. A live Nov 21, 2026 snapshot
(https://hyperliquidguide.com/guides/trading/
hyperliquid-funding-rate-arbitrage) shows most markets resting at
exactly 0.00125%/hr = 10.95% APR (the interest component) and SOL
at -12.39% APR — both far inside the +/-25% trigger band, which
is why the trigger is expected to stay flat in ordinary regimes.
"""

import math

import numpy as np

# Trigger thresholds (fixed a priori from the Dec 4 measurement,
# NOT tuned to this window's PnL).
WINDOW_HOURS = 720  # trailing 30 days
TRIGGER_MEAN_APR_PCT = 25.0  # trailing-30d mean funding, APR-equivalent
# 25% APR as an hourly rate: 0.25 / 8760.
TRIGGER_MEAN_RATE = TRIGGER_MEAN_APR_PCT / 100.0 / 8760.0
TRIGGER_POS_SHARE = 0.80  # share of trailing 720h strictly positive
TRIGGER_NEG_SHARE = 0.80  # share of trailing 720h strictly negative

HOURS_PER_YEAR = 8760.0


def mean_rate_to_apr_pct(mean_hourly_rate: float) -> float:
    """Mean hourly funding rate -> APR-equivalent (%)."""
    return float(mean_hourly_rate) * HOURS_PER_YEAR * 100.0


def apr_pct_to_mean_rate(apr_pct: float) -> float:
    """APR-equivalent (%) -> mean hourly funding rate."""
    return float(apr_pct) / 100.0 / HOURS_PER_YEAR


def evaluate_trigger(mean_30d: float, pos_share: float,
                     neg_share: float) -> int:
    """Deployment direction for one coin at one daily evaluation.

    Returns +1 (standard: short perp + long spot), -1 (reverse:
    long perp + short spot), or 0 (flat). NaN inputs never deploy.
    Both legs of the trigger must hold: the magnitude leg
    (|30d mean| > 25% APR-equivalent) AND the persistence leg
    (> 80% of trailing 720h on the same side).
    """
    if (mean_30d is None or pos_share is None or neg_share is None):
        return 0
    try:
        mean_30d = float(mean_30d)
        pos_share = float(pos_share)
        neg_share = float(neg_share)
    except (TypeError, ValueError):
        return 0
    if (math.isnan(mean_30d) or math.isnan(pos_share)
            or math.isnan(neg_share)):
        return 0
    if mean_30d > TRIGGER_MEAN_RATE and pos_share > TRIGGER_POS_SHARE:
        return 1
    if mean_30d < -TRIGGER_MEAN_RATE and neg_share > TRIGGER_NEG_SHARE:
        return -1
    return 0


def trigger_stats(mean_30d: np.ndarray, pos_share: np.ndarray,
                  neg_share: np.ndarray) -> dict:
    """Summary of a coin's trigger series over a window.

    ``mean_30d`` / ``pos_share`` / ``neg_share`` are the trailing-720h
    series (NaN where the window is incomplete). Returns the max/min
    30d-mean APR, the max positive/negative shares, and the number
    of DAILY evaluations (00:00 UTC bars — identified by the caller
    passing only daily rows) that would deploy standard / reverse.
    """
    mean = np.asarray(mean_30d, dtype=float)
    pos = np.asarray(pos_share, dtype=float)
    neg = np.asarray(neg_share, dtype=float)
    valid = ~np.isnan(mean) & ~np.isnan(pos) & ~np.isnan(neg)
    if not valid.any():
        return {"n_evaluated": 0, "max_mean_apr_pct": None,
                "min_mean_apr_pct": None, "max_pos_share": None,
                "max_neg_share": None, "days_trigger_std": 0,
                "days_trigger_rev": 0}
    mean_v = mean[valid]
    return {
        "n_evaluated": int(valid.sum()),
        "max_mean_apr_pct": float(np.nanmax(mean_v) * HOURS_PER_YEAR * 100.0),
        "min_mean_apr_pct": float(np.nanmin(mean_v) * HOURS_PER_YEAR * 100.0),
        "max_pos_share": float(np.nanmax(pos[valid])),
        "max_neg_share": float(np.nanmax(neg[valid])),
        "days_trigger_std": int(
            ((mean_v > TRIGGER_MEAN_RATE)
             & (pos[valid] > TRIGGER_POS_SHARE)).sum()),
        "days_trigger_rev": int(
            ((mean_v < -TRIGGER_MEAN_RATE)
             & (neg[valid] > TRIGGER_NEG_SHARE)).sum()),
    }
