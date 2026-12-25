"""Market beta of carry funding income (batch 76).

Always-on carry (short perp + long spot, $10k/coin) is treated
as market-neutral, but the funding leg itself may covary with
the market: funding is typically rich in rallies and can turn
negative in selloffs. Here, daily funding income per coin and
for the basket vs BTC daily log return (last hourly close of
the UTC day vs previous day): Pearson corr, OLS beta in income
$ per 1% BTC move, and corr on BTC down-days only.
Funding-income diagnostic only; spot leg/costs and perp price
PnL not modelled. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_beta_market import risk as R
from strategies.carry_funding_beta_market.funding_loader import (
    load_aligned, load_closes)

__all__ = ["daily_income", "daily_log_returns", "beta_stats",
           "run_audit", "summary_lines"]


def daily_income(t_ms, rates, notional=R.NOTIONAL_USD,
                 min_hours=R.MIN_DAY_HOURS):
    """(day_index, income_usd[n_days, n_coins]) near-full days only.

    Income per coin per day = sum of hourly funding rates that
    UTC day x notional (short perp receives rate x notional)."""
    day = np.asarray(t_ms, dtype=np.int64) // R.DAY_MS
    rates = np.asarray(rates, dtype=float)
    days, out = [], []
    for d in np.unique(day):
        m = day == d
        if m.sum() >= min_hours:
            days.append(int(d))
            out.append(rates[m].sum(axis=0) * notional)
    return np.array(days, dtype=np.int64), np.array(out)


def daily_log_returns(t_ms, closes):
    """{day_index: log return} from each day's last hourly close
    vs the previous calendar day's last close (both must exist)."""
    day = np.asarray(t_ms, dtype=np.int64) // R.DAY_MS
    closes = np.asarray(closes, dtype=float)
    last = {}
    for d, c in zip(day.tolist(), closes.tolist()):
        if c > 0:
            last[int(d)] = float(c)  # t sorted: last write wins
    return {d: float(np.log(last[d] / last[d - 1]))
            for d in sorted(last) if (d - 1) in last}


def _corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def beta_stats(income, btc_ret):
    """Corr / beta / down-day corr for one daily income series."""
    income = np.asarray(income, float)
    btc_ret = np.asarray(btc_ret, float)
    n = len(income)
    if n < 3 or btc_ret.std() == 0:
        return {"days": int(n), "corr": None,
                "beta_usd_per_1pct": None, "intercept_usd": None,
                "down_days": int((btc_ret < 0).sum()),
                "down_day_corr": None,
                "mean_income_usd": float(income.mean()) if n else None,
                "mean_income_down_usd": None,
                "mean_income_up_usd": None}
    slope = float(np.cov(income, btc_ret, ddof=0)[0, 1]
                  / np.var(btc_ret))
    down = btc_ret < 0
    return {
        "days": int(n),
        "corr": _corr(income, btc_ret),
        # slope is $ per unit log return; x0.01 -> $ per 1% move
        "beta_usd_per_1pct": slope * 0.01,
        "intercept_usd": float(income.mean() - slope * btc_ret.mean()),
        "down_days": int(down.sum()),
        "down_day_corr": _corr(income[down], btc_ret[down]),
        "mean_income_usd": float(income.mean()),
        "mean_income_down_usd": (float(income[down].mean())
                                 if down.any() else None),
        "mean_income_up_usd": (float(income[~down].mean())
                               if (~down).any() else None),
    }


def run_audit(funding_dir=None, candle_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    ct, closes = (load_closes("BTC", candle_dir) if candle_dir
                  else load_closes("BTC"))
    days, income = daily_income(t, rates)
    rets = daily_log_returns(ct, closes)
    keep = [i for i, d in enumerate(days) if int(d) in rets]
    days = days[keep]
    income = income[keep]
    btc_ret = np.array([rets[int(d)] for d in days])
    per_coin = {R.COINS[j]: beta_stats(income[:, j], btc_ret)
                for j in range(len(R.COINS))}
    basket_income = income.sum(axis=1)
    basket = beta_stats(basket_income, btc_ret)
    basket_rate = rates.mean(axis=1)
    passes = bool(basket["corr"] is not None
                  and abs(basket["corr"])
                  <= R.GATE_MAX_ABS_BASKET_CORR)
    gate = {"basket_corr": basket["corr"],
            "abs_basket_corr": (abs(basket["corr"])
                                if basket["corr"] is not None else None),
            "max_abs_basket_corr": R.GATE_MAX_ABS_BASKET_CORR,
            "days": int(len(days)), "hours": int(len(t)),
            "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)), "days": int(len(days)),
            "btc_daily_log_ret_mean": float(btc_ret.mean()),
            "btc_daily_log_ret_std": float(btc_ret.std()),
            "per_coin": per_coin, "basket": basket,
            "basket_apr_pct": float(basket_rate.mean()
                                    * R.HOURS_PER_YEAR * 100.0),
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    def f(v, nd=3):
        return "n/a" if v is None else f"{v:.{nd}f}"
    lines = []
    for name, s in list(res["per_coin"].items()) + [("BASKET",
                                                     res["basket"])]:
        lines.append(
            f"BETA {name} days={s['days']} corr={f(s['corr'])} "
            f"beta=${f(s['beta_usd_per_1pct'], 2)}/1pct "
            f"downDays={s['down_days']} "
            f"downCorr={f(s['down_day_corr'])} "
            f"meanInc=${f(s['mean_income_usd'], 2)}/d "
            f"downInc=${f(s['mean_income_down_usd'], 2)}/d "
            f"upInc=${f(s['mean_income_up_usd'], 2)}/d")
    lines.append(f"BASKET basketAPR={res['basket_apr_pct']:.2f}% "
                 f"netIncome=${res['basket_net_income_usd']:.2f}")
    return lines
