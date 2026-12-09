"""Unit tests for carry_v4. No network: all funding is synthetic.

Live HTTP is never touched: fetch_funding_history /
fetch_sol_funding are tested only through their pure helpers
(hour-flooring is covered by construction in build_frame), and
the trigger / execution / backtest paths use synthetic funding
frames only.

v4 deltas vs v3 pinned here: the regime trigger (30d mean beyond
+/-25% APR with >80% of trailing 720h on the same side), the
honest spot-leg cost model (spot maker 4.0bp + perp maker 1.5bp
per leg change), per-coin independent deployment, and the
reverse direction (long perp + short spot when funding is deeply
negative).
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.carry_v4 import backtest, execution, funding, trigger
from strategies.carry_v4.funding import COINS

BASE_T = 1_700_000_000_000  # not midnight-aligned on purpose
HOUR = 3_600_000
DAY = 24 * HOUR
# Midnight-aligned base: 2026-09-10 00:00 UTC = 1788998400000
# (verified: 1788998400 % 86400 == 0).
MID_T = 1788998400000


def _funding_df(rate, n=2000, start=MID_T):
    """Constant-rate synthetic funding series."""
    return pd.DataFrame({
        "t": (start + np.arange(n) * HOUR).astype("int64"),
        "funding_rate": np.full(n, rate, dtype=float),
    })


def _frame_from_rates(rates, n=2000, start=MID_T):
    """Hourly frame with per-coin constant funding rates.

    ``rates`` maps coin -> hourly funding rate. Trigger columns are
    added (720h rolling, so the first 719 rows are NaN and never
    trigger — tests use rows past the warmup).
    """
    dfs = {c: _funding_df(rates.get(c, 0.0), n=n, start=start)
           for c in COINS}
    grid = pd.DataFrame(
        {"t": (start + np.arange(n) * HOUR).astype("int64")})
    for coin in COINS:
        grid = grid.merge(
            dfs[coin].rename(columns={"funding_rate": f"fund_{coin}"}),
            on="t", how="left")
    return funding.add_trigger_columns(grid)


class TestTriggerConstants(unittest.TestCase):
    def test_trigger_mean_rate_is_25pct_apr(self):
        # 25% APR / 8760 hours.
        self.assertAlmostEqual(trigger.TRIGGER_MEAN_RATE,
                               0.25 / 8760.0, places=12)
        self.assertAlmostEqual(
            trigger.mean_rate_to_apr_pct(trigger.TRIGGER_MEAN_RATE),
            25.0, places=9)

    def test_window_is_720h(self):
        self.assertEqual(trigger.WINDOW_HOURS, 720)

    def test_shares_are_80pct(self):
        self.assertEqual(trigger.TRIGGER_POS_SHARE, 0.80)
        self.assertEqual(trigger.TRIGGER_NEG_SHARE, 0.80)


class TestEvaluateTrigger(unittest.TestCase):
    def test_standard_deploys_above_25pct_with_persistence(self):
        self.assertEqual(
            trigger.evaluate_trigger(0.00003, 0.85, 0.15), 1)

    def test_reverse_deploys_below_minus_25pct_with_persistence(self):
        self.assertEqual(
            trigger.evaluate_trigger(-0.00003, 0.15, 0.85), -1)

    def test_mean_below_band_never_deploys(self):
        # 8.5% APR (the Dec 4 HYPE measurement) is inside the band.
        self.assertEqual(
            trigger.evaluate_trigger(0.085 / 8760.0, 0.95, 0.05), 0)
        # 10.95% APR (the 0.00125%/hr interest-component baseline).
        self.assertEqual(
            trigger.evaluate_trigger(0.0000125, 1.0, 0.0), 0)

    def test_high_mean_without_persistence_never_deploys(self):
        # Mean above 25% but only 79% of hours positive.
        self.assertEqual(
            trigger.evaluate_trigger(0.00003, 0.79, 0.21), 0)
        self.assertEqual(
            trigger.evaluate_trigger(-0.00003, 0.21, 0.79), 0)

    def test_boundary_is_strict(self):
        # Exactly at the 25% mean / exactly 80% share: no deploy.
        self.assertEqual(
            trigger.evaluate_trigger(trigger.TRIGGER_MEAN_RATE, 0.9, 0.1), 0)
        self.assertEqual(
            trigger.evaluate_trigger(0.00003, 0.80, 0.20), 0)

    def test_nan_never_deploys(self):
        self.assertEqual(
            trigger.evaluate_trigger(float("nan"), 0.9, 0.1), 0)
        self.assertEqual(
            trigger.evaluate_trigger(0.00003, float("nan"), 0.1), 0)
        self.assertEqual(
            trigger.evaluate_trigger(0.00003, 0.9, None), 0)

    def test_trigger_stats_counts_daily_deploys(self):
        mean = np.array([0.00003, 0.00001, -0.00003, float("nan")])
        pos = np.array([0.9, 0.9, 0.1, 0.9])
        neg = np.array([0.1, 0.1, 0.9, 0.1])
        stats = trigger.trigger_stats(mean, pos, neg)
        self.assertEqual(stats["n_evaluated"], 3)
        self.assertEqual(stats["days_trigger_std"], 1)
        self.assertEqual(stats["days_trigger_rev"], 1)
        self.assertAlmostEqual(stats["max_mean_apr_pct"],
                               0.00003 * 8760 * 100, places=9)
        self.assertAlmostEqual(stats["min_mean_apr_pct"],
                               -0.00003 * 8760 * 100, places=9)


class TestExecutionCosts(unittest.TestCase):
    def test_honest_leg_change_cost(self):
        # Spot maker 4.0bp + perp maker 1.5bp = 5.5bp per leg change.
        self.assertAlmostEqual(execution.SPOT_MAKER_RATE, 0.00040, places=12)
        self.assertAlmostEqual(execution.PERP_MAKER_RATE, 0.00015, places=12)
        self.assertAlmostEqual(execution.LEG_CHANGE_COST_RATE, 0.00055,
                               places=12)
        self.assertAlmostEqual(execution.ROUND_TRIP_COST_RATE, 0.0011,
                               places=12)

    def test_open_close_and_switch_costs(self):
        self.assertAlmostEqual(execution.OPEN_CLOSE_COST_USD, 5.50, places=9)
        self.assertAlmostEqual(execution.SWITCH_COST_USD, 11.00, places=9)

    def test_spot_free_sensitivity(self):
        # Perp-maker only: 1.5bp per leg change.
        self.assertAlmostEqual(execution.SPOT_FREE_OPEN_CLOSE_USD, 1.50,
                               places=9)
        self.assertAlmostEqual(execution.SPOT_FREE_SWITCH_USD, 3.00, places=9)

    def test_rotation_bar_in_apr_terms(self):
        # Switch $11.00 over a 168h hold on $10k:
        # 11/10000 x 8760/168 x 100 = 5.73...% APR; bar is 2x.
        self.assertAlmostEqual(execution.ROTATION_COST_APR_PCT,
                               11.0 / 10_000 * 8760 / 168 * 100, places=9)
        self.assertAlmostEqual(execution.ROTATION_BAR_APR_PCT,
                               2 * execution.ROTATION_COST_APR_PCT, places=9)

    def test_should_flip_threshold(self):
        # Candidate earns +0.0001/hr, incumbent earns -0.0001/hr:
        # gap = 2 x 0.0001 x 8760 x 100 = 175.2 APR points > bar.
        self.assertTrue(execution.should_flip(0.0001, -0.0001))
        # Gap 8.76 points (1e-5/hr) does not clear the bar.
        self.assertFalse(execution.should_flip(0.00002, 0.00001))
        self.assertFalse(execution.should_flip(float("nan"), 0.00001))

    def test_min_hold(self):
        self.assertEqual(execution.MIN_HOLD_HOURS, 168)


class TestTriggerColumns(unittest.TestCase):
    def test_constant_hot_series_triggers_after_warmup(self):
        # Constant +0.00004/hr = 35.04% APR, 100% positive hours.
        df = _frame_from_rates({"BTC": 0.00004, "ETH": 0.0,
                                "HYPE": 0.0, "SOL": 0.0})
        row = df.iloc[719]  # first row with a full 720h window
        self.assertAlmostEqual(row["mean30d_BTC"], 0.00004, places=12)
        self.assertAlmostEqual(row["pos30d_BTC"], 1.0, places=12)
        self.assertAlmostEqual(row["neg30d_BTC"], 0.0, places=12)
        self.assertTrue(np.isnan(df["mean30d_BTC"].iloc[718]))

    def test_constant_baseline_series_never_triggers(self):
        # 0.00125%/hr = 10.95% APR, 100% positive — inside the band.
        df = _frame_from_rates({"BTC": 0.0000125})
        row = df.iloc[1000]
        self.assertAlmostEqual(
            trigger.mean_rate_to_apr_pct(row["mean30d_BTC"]), 10.95,
            places=2)
        self.assertEqual(
            trigger.evaluate_trigger(row["mean30d_BTC"],
                                     row["pos30d_BTC"],
                                     row["neg30d_BTC"]), 0)


class TestSignals(unittest.TestCase):
    def test_never_deploys_in_baseline_regime(self):
        # All coins at the 10.95% APR baseline: no deployment ever.
        df = backtest.add_signals(
            _frame_from_rates({c: 0.0000125 for c in COINS}))
        for coin in COINS:
            self.assertEqual(df[f"deploy_{coin}"].unique().tolist(), [0])
            self.assertEqual(df[f"action_{coin}"].unique().tolist(), ["flat"])

    def test_opens_on_trigger_and_holds_through_min_hold(self):
        # BTC hot (+35.04% APR) from the start; others flat.
        df = backtest.add_signals(
            _frame_from_rates({"BTC": 0.00004, "ETH": 0.0,
                               "HYPE": 0.0, "SOL": 0.0}))
        # First midnight bar with a full 720h window is row 720
        # (t = MID_T + 720h = midnight, 30 days in).
        self.assertEqual(df["action_BTC"].iloc[720], "open")
        self.assertEqual(df["deploy_BTC"].iloc[720], 1)
        # Still held 100h later (inside the 168h min hold).
        self.assertEqual(df["action_BTC"].iloc[820], "hold")
        self.assertEqual(df["deploy_BTC"].iloc[820], 1)
        # No other coin deploys.
        for coin in ("ETH", "HYPE", "SOL"):
            self.assertEqual(df[f"deploy_{coin}"].unique().tolist(), [0])

    def test_closes_when_trigger_goes_flat_after_min_hold(self):
        # BTC hot for 40 days, then flat (0.0000125 baseline).
        n = 2000
        rates = np.concatenate([
            np.full(40 * 24, 0.00004), np.full(n - 40 * 24, 0.0000125)])
        dfs = {"BTC": pd.DataFrame({
            "t": (MID_T + np.arange(n) * HOUR).astype("int64"),
            "funding_rate": rates})}
        for c in ("ETH", "HYPE", "SOL"):
            dfs[c] = _funding_df(0.0, n=n)
        grid = pd.DataFrame(
            {"t": (MID_T + np.arange(n) * HOUR).astype("int64")})
        for coin in COINS:
            grid = grid.merge(
                dfs[coin].rename(
                    columns={"funding_rate": f"fund_{coin}"}),
                on="t", how="left")
        df = backtest.add_signals(funding.add_trigger_columns(grid))
        # Opens at row 720 (first trigger evaluation with warmup).
        self.assertEqual(df["action_BTC"].iloc[720], "open")
        # The 30d mean decays below 25% once the hot block leaves
        # the trailing window; the close must come after the 168h
        # min hold (row 720 + 168 = 888) and at a midnight bar.
        closes = df.index[df["action_BTC"] == "close"].tolist()
        self.assertEqual(len(closes), 1)
        self.assertGreaterEqual(closes[0], 888)
        self.assertEqual(df["deploy_BTC"].iloc[closes[0]], 0)

    def test_reverse_deploys_when_funding_deeply_negative(self):
        # SOL at -0.00004/hr = -35.04% APR, 100% negative hours.
        df = backtest.add_signals(
            _frame_from_rates({"SOL": -0.00004, "BTC": 0.0,
                               "ETH": 0.0, "HYPE": 0.0}))
        self.assertEqual(df["action_SOL"].iloc[720], "open")
        self.assertEqual(df["deploy_SOL"].iloc[720], -1)

    def test_no_decision_off_midnight(self):
        # Hot BTC: decisions only at midnight bars — a non-midnight
        # bar right after the open must be "hold", never "open".
        df = backtest.add_signals(
            _frame_from_rates({"BTC": 0.00004}))
        self.assertEqual(df["action_BTC"].iloc[721], "hold")
        # And the bar before the first trigger evaluation is flat.
        self.assertEqual(df["action_BTC"].iloc[719], "flat")


class TestSimulate(unittest.TestCase):
    def _rows(self, n=30, fund=0.00004, deploy=None, actions=None):
        deploy = deploy if deploy is not None else [1] * 11 + [0] * 19
        actions = actions if actions is not None else (
            ["open"] + ["hold"] * 9 + ["close"] + ["flat"] * 19)
        rows = {"t": (MID_T + np.arange(n) * HOUR).astype("int64")}
        for c in COINS:
            rows[f"fund_{c}"] = np.full(
                n, fund if c == "BTC" else 0.0)
            rows[f"deploy_{c}"] = np.array(
                deploy if c == "BTC" else [0] * n)
            rows[f"action_{c}"] = (
                actions if c == "BTC" else ["flat"] * n)
        return pd.DataFrame(rows)

    def test_funding_accrual_and_fees_hand_computed(self):
        # Open BTC at bar 0, hold 10 bars at +0.00004/hr, close at
        # bar 10. Funding accrues on bars 1..10 (held entering
        # each): 10 x $10,000 x 0.00004 = $4.00. Fees: 2 leg
        # changes x $5.50 = $11.00. Net -$7.00.
        res = backtest.simulate(self._rows())
        pc = res["per_coin"]["BTC"]
        self.assertAlmostEqual(pc["funding_usd"], 4.0, places=9)
        self.assertAlmostEqual(pc["fees_usd"], 11.0, places=9)
        self.assertAlmostEqual(pc["net_usd"], -7.0, places=9)
        self.assertEqual(pc["opens"], 1)
        self.assertEqual(pc["closes"], 1)
        self.assertEqual(pc["hours"], 10)
        self.assertAlmostEqual(pc["apr_std_pct"], pc["apr_pct"], places=9)
        self.assertAlmostEqual(pc["apr_rev_pct"], 0.0, places=9)

    def test_reverse_direction_earns_negative_funding(self):
        # Reverse deployment (-1) on SOL at -0.00004/hr earns
        # +$10,000 x 0.00004 per hour: 10 bars = $4.00.
        n = 30
        rows = {"t": (MID_T + np.arange(n) * HOUR).astype("int64")}
        for c in COINS:
            rows[f"fund_{c}"] = np.full(
                n, -0.00004 if c == "SOL" else 0.0)
            rows[f"deploy_{c}"] = np.array(
                [-1] * 11 + [0] * 19 if c == "SOL" else [0] * n)
            rows[f"action_{c}"] = (
                ["open"] + ["hold"] * 9 + ["close"] + ["flat"] * 19
                if c == "SOL" else ["flat"] * n)
        res = backtest.simulate(pd.DataFrame(rows))
        pc = res["per_coin"]["SOL"]
        self.assertAlmostEqual(pc["funding_usd"], 4.0, places=9)
        self.assertAlmostEqual(pc["funding_rev_usd"], 4.0, places=9)
        self.assertAlmostEqual(pc["funding_std_usd"], 0.0, places=9)
        # Net of fees: $4.00 funding - $11.00 (open + close) = -$7.00.
        self.assertAlmostEqual(pc["net_rev_usd"], -7.0, places=9)
        self.assertAlmostEqual(pc["apr_rev_pct"],
                               -7.0 / 10_000 * 8760 / 30 * 100, places=6)

    def test_spot_free_sensitivity_reprices_same_events(self):
        rows = self._rows()
        res_free = backtest.simulate(
            rows, leg_change_cost=execution.SPOT_FREE_OPEN_CLOSE_USD)
        # Same $4.00 funding; fees 2 x $1.50 = $3.00; net +$1.00.
        self.assertAlmostEqual(
            res_free["per_coin"]["BTC"]["funding_usd"], 4.0, places=9)
        self.assertAlmostEqual(
            res_free["per_coin"]["BTC"]["fees_usd"], 3.0, places=9)
        self.assertAlmostEqual(
            res_free["per_coin"]["BTC"]["net_usd"], 1.0, places=9)

    def test_window_end_close_charged(self):
        n = 5
        rows = {"t": (MID_T + np.arange(n) * HOUR).astype("int64")}
        for c in COINS:
            rows[f"fund_{c}"] = np.zeros(n)
            rows[f"deploy_{c}"] = np.array(
                [1] * 5 if c == "BTC" else [0] * n)
            rows[f"action_{c}"] = (
                ["open"] + ["hold"] * 4 if c == "BTC" else ["flat"] * n)
        res = backtest.simulate(pd.DataFrame(rows))
        # Open $5.50 + window-end close $5.50.
        self.assertAlmostEqual(
            res["per_coin"]["BTC"]["fees_usd"], 11.0, places=9)
        self.assertEqual(res["per_coin"]["BTC"]["closes"], 1)

    def test_zero_trades_when_never_deployed(self):
        n = 50
        rows = {"t": (MID_T + np.arange(n) * HOUR).astype("int64")}
        for c in COINS:
            rows[f"fund_{c}"] = np.full(n, 0.0000125)
            rows[f"deploy_{c}"] = np.zeros(n, dtype=int)
            rows[f"action_{c}"] = ["flat"] * n
        res = backtest.simulate(pd.DataFrame(rows))
        self.assertEqual(res["opens"], 0)
        self.assertEqual(res["net_usd"], 0.0)
        for c in COINS:
            self.assertAlmostEqual(
                res["per_coin"][c]["apr_pct"], 0.0, places=9)


class TestFundingFrame(unittest.TestCase):
    def test_build_frame_missing_funding_raises(self):
        dfs = {c: _funding_df(0.00001, n=100) for c in COINS}
        # HYPE truncated: last 10 bars missing.
        dfs["HYPE"] = _funding_df(0.00001, n=90)
        with self.assertRaises(ValueError):
            funding.build_frame(MID_T, MID_T + 100 * HOUR,
                                funding_dfs=dfs)

    def test_build_frame_clips_to_window(self):
        dfs = {c: _funding_df(0.00001, n=2000) for c in COINS}
        df = funding.build_frame(MID_T, MID_T + 100 * HOUR,
                                 funding_dfs=dfs)
        self.assertEqual(len(df), 100)
        self.assertEqual(df["t"].iloc[0], MID_T)
        self.assertEqual(df["t"].iloc[-1], MID_T + 99 * HOUR)


if __name__ == "__main__":
    unittest.main()
