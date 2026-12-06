"""Carry v2 tests. Network-free, synthetic data only.

Live HTTP is never touched: fetch_predicted_funding is tested with
a mocked urllib.request.urlopen, and the backtest/simulate paths
use synthetic funding frames only.
"""

import importlib.util
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.carry_v2 import backtest, execution, gate
from strategies.carry_v2.gate import COINS, GATE_RATE
from strategies import registry

BASE_T = 1_700_000_000_000
HOUR = 3_600_000


def _funding_df(rate, n=400, start=BASE_T):
    """Constant-rate synthetic funding series."""
    return pd.DataFrame({
        "t": (start + np.arange(n) * HOUR).astype("int64"),
        "funding_rate": np.full(n, rate, dtype=float),
    })


def _grid(n=400, start=BASE_T):
    return pd.DataFrame(
        {"t": (start + np.arange(n) * HOUR).astype("int64")}
    )


def _load_simulate():
    # simulate() lives in backtest.py; run_backtest.py only drives it.
    return backtest.simulate, None


def _signal_frame(rows):
    return pd.DataFrame(rows)


class TestCarryV2Registration(unittest.TestCase):
    def test_registered(self):
        self.assertIn("carry_v2", registry.REGISTRY)

    def test_spec_fields(self):
        spec = registry.REGISTRY["carry_v2"]
        self.assertEqual(spec.slug, "carry_v2")
        self.assertEqual(spec.warmup_bars, 168)
        self.assertIn("pandabull", spec.source_url)


class TestGateIndicators(unittest.TestCase):
    def test_gate_rate_constant(self):
        self.assertAlmostEqual(GATE_RATE, 0.000025, places=12)

    def test_24h_mean_hand_computed_constant(self):
        dfs = {
            "BTC": _funding_df(0.0001),
            "ETH": _funding_df(0.00002),
            "HYPE": _funding_df(0.00005),
        }
        df = gate.add_indicators(_grid(), funding_dfs=dfs)
        # 24h mean of a constant is the constant.
        self.assertAlmostEqual(df["fund_24h_BTC"].iloc[199], 0.0001, places=12)
        self.assertAlmostEqual(df["fund_7d_ETH"].iloc[199], 0.00002, places=12)
        # Gate: BTC (1e-4) and HYPE (5e-5) pass 2.5e-5; ETH does not.
        self.assertTrue(df["gate_BTC"].iloc[199])
        self.assertTrue(df["gate_HYPE"].iloc[199])
        self.assertFalse(df["gate_ETH"].iloc[199])
        # gate_top picks the gated coin with the highest 7d avg: BTC.
        self.assertEqual(df["gate_top"].iloc[199], "BTC")

    def test_gate_top_none_when_nothing_gated(self):
        dfs = {c: _funding_df(0.00001) for c in COINS}
        df = gate.add_indicators(_grid(), funding_dfs=dfs)
        self.assertIsNone(df["gate_top"].iloc[199])
        self.assertFalse(df["gate_BTC"].iloc[199])

    def test_gate_boundary_not_strictly_above(self):
        # Rate exactly at the gate: 24h mean == GATE_RATE must NOT pass
        # (gate is strictly greater-than).
        dfs = {c: _funding_df(GATE_RATE) for c in COINS}
        df = gate.add_indicators(_grid(), funding_dfs=dfs)
        self.assertFalse(df["gate_BTC"].iloc[199])
        self.assertIsNone(df["gate_top"].iloc[199])

    def test_missing_funding_raises(self):
        dfs = {
            "BTC": _funding_df(0.0001),
            "ETH": _funding_df(0.0001),
            # HYPE truncated: last 10 bars missing.
            "HYPE": _funding_df(0.0001, n=390),
        }
        with self.assertRaises(ValueError):
            gate.add_indicators(_grid(), funding_dfs=dfs)


class TestPredictedAgreement(unittest.TestCase):
    def test_agrees_when_both_positive(self):
        self.assertTrue(gate.check_predicted_agreement(0.00003, 0.00002))

    def test_agrees_without_current_rate(self):
        self.assertTrue(gate.check_predicted_agreement(0.00003))

    def test_disagrees_when_predicted_negative(self):
        self.assertFalse(gate.check_predicted_agreement(-0.00001, 0.00002))

    def test_disagrees_when_predicted_zero(self):
        self.assertFalse(gate.check_predicted_agreement(0.0, 0.00002))

    def test_disagrees_when_current_negative(self):
        self.assertFalse(gate.check_predicted_agreement(0.00003, -0.00001))

    def test_disagrees_on_nan(self):
        self.assertFalse(gate.check_predicted_agreement(float("nan"), 0.00002))

    def test_parse_predicted_funding_list_shape(self):
        body = [{"coin": "BTC", "fundingRate": "0.0000125",
                 "nextFundingTime": 1796500000000}]
        self.assertAlmostEqual(
            gate.parse_predicted_funding(body, "BTC"), 0.0000125, places=12)

    def test_parse_predicted_funding_prefers_predicted_key(self):
        body = [{"coin": "ETH", "predictedFundingRate": "0.00004",
                 "fundingRate": "0.00001"}]
        self.assertAlmostEqual(
            gate.parse_predicted_funding(body, "ETH"), 0.00004, places=12)

    def test_parse_predicted_funding_raises_on_garbage(self):
        with self.assertRaises(ValueError):
            gate.parse_predicted_funding([{"coin": "BTC"}], "BTC")

    def test_fetch_predicted_funding_mocked(self):
        payload = json.dumps(
            [{"coin": "HYPE", "fundingRate": "0.00003"}]).encode()

        class _Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return payload

        with mock.patch("urllib.request.urlopen", return_value=_Resp()) as m:
            rate = gate.fetch_predicted_funding("HYPE")
        self.assertAlmostEqual(rate, 0.00003, places=12)
        # The request must be a POST to the info endpoint.
        req = m.call_args.args[0]
        self.assertEqual(req.full_url, gate.HYPERLIQUID_INFO_URL)
        self.assertEqual(
            json.loads(req.data), {"type": "predictedFunding", "coin": "HYPE"})


class TestExecutionCosts(unittest.TestCase):
    def test_blended_leg_cost(self):
        # 0.8 x 0.00020 + 0.2 x 0.00055 = 0.00027.
        self.assertAlmostEqual(execution.BLENDED_LEG_COST, 0.00027, places=12)

    def test_open_close_and_switch_costs(self):
        self.assertAlmostEqual(execution.OPEN_CLOSE_COST_USD, 5.40, places=9)
        self.assertAlmostEqual(execution.SWITCH_COST_USD, 10.80, places=9)
        self.assertAlmostEqual(
            execution.leg_cost_usd(legs=2), 5.40, places=9)

    def test_rotation_threshold(self):
        # 2x switch cost = $21.60 over 168h x $10k -> 1.2857e-05/hr gap.
        self.assertAlmostEqual(
            execution.ROTATION_GAIN_THRESHOLD_USD, 21.60, places=9)
        self.assertAlmostEqual(
            execution.ROTATION_GAP_RATE, 21.60 / (168 * 10_000), places=12)
        self.assertTrue(execution.should_rotate(0.00003, 0.00001))
        self.assertFalse(execution.should_rotate(0.00002, 0.00001))
        self.assertFalse(execution.should_rotate(0.00001, 0.00003))

    def test_min_hold(self):
        self.assertEqual(execution.MIN_HOLD_HOURS, 168)


class TestSignals(unittest.TestCase):
    def _frame(self, n=400, gate_top=None, fund_7d=None, fund_24h=None):
        rows = {"t": (BASE_T + np.arange(n) * HOUR).astype("int64")}
        for c in COINS:
            rows[f"fund_7d_{c}"] = np.full(n, (fund_7d or {}).get(c, 0.0))
            rows[f"fund_24h_{c}"] = np.full(n, (fund_24h or {}).get(c, 0.0))
        rows["gate_top"] = gate_top if gate_top is not None else [None] * n
        rows["fund_7d_top"] = np.zeros(n)
        rows["funding_rank"] = ["BTC"] * n
        return pd.DataFrame(rows)

    def test_no_open_when_nothing_gated(self):
        df = backtest.add_signals(self._frame())
        self.assertEqual(df["farm_action"].unique().tolist(), ["flat"])
        self.assertTrue(df["farm_coin"].isna().all())

    def test_opens_on_gated_coin(self):
        gt = [None] * 100 + ["HYPE"] * 300
        df = backtest.add_signals(self._frame(
            gate_top=gt, fund_7d={"HYPE": 0.00003},
            fund_24h={"HYPE": 0.00003}))
        self.assertEqual(df["farm_action"].iloc[100], "open")
        self.assertEqual(df["farm_coin"].iloc[100], "HYPE")
        self.assertTrue(df["long_entry"].iloc[100])

    def test_min_hold_blocks_early_exit(self):
        # HYPE 24h mean turns negative 50h after open; min hold is
        # 168h, so the carry must still be held at bar 150.
        gt = [None] * 100 + ["HYPE"] * 300
        r24 = {"HYPE": 0.00003}
        df = backtest.add_signals(self._frame(
            gate_top=gt, fund_7d={"HYPE": 0.00003}, fund_24h=r24))
        # Rebuild with 24h turning negative after the open.
        rows = self._frame(gate_top=gt, fund_7d={"HYPE": 0.00003},
                           fund_24h={"HYPE": 0.00003})
        rows.loc[150:, "fund_24h_HYPE"] = -0.00001
        df = backtest.add_signals(rows)
        self.assertEqual(df["farm_action"].iloc[150], "hold")
        self.assertEqual(df["farm_coin"].iloc[150], "HYPE")
        # After 168h held (bar 100 + 168 = 268), the negative 24h
        # mean closes the carry.
        self.assertEqual(df["farm_action"].iloc[268], "close")
        self.assertIsNone(df["farm_coin"].iloc[268])
        self.assertTrue(df["long_exit"].iloc[268])

    def test_min_hold_blocks_early_switch(self):
        # BTC gated and beating HYPE by a wide 7d gap 50h after the
        # HYPE open: must NOT switch before the 168h hold expires.
        gt = [None] * 100 + ["HYPE"] * 50 + ["BTC"] * 250
        rows = self._frame(
            gate_top=gt,
            fund_7d={"HYPE": 0.00001, "BTC": 0.00005},
            fund_24h={"HYPE": 0.00003, "BTC": 0.00004})
        df = backtest.add_signals(rows)
        self.assertEqual(df["farm_action"].iloc[150], "hold")
        # At bar 268 (168h held) the rotation fires.
        self.assertEqual(df["farm_action"].iloc[268], "switch")
        self.assertEqual(df["farm_coin"].iloc[268], "BTC")

    def test_no_switch_when_gap_below_rotation_bar(self):
        # BTC gated but only 0.5e-05/hr above HYPE on 7d: below the
        # 1.2857e-05/hr rotation gap, so no switch ever.
        gt = [None] * 100 + ["HYPE"] * 50 + ["BTC"] * 250
        rows = self._frame(
            gate_top=gt,
            fund_7d={"HYPE": 0.00002, "BTC": 0.000025},
            fund_24h={"HYPE": 0.00003, "BTC": 0.00004})
        df = backtest.add_signals(rows)
        self.assertNotIn("switch", df["farm_action"].unique())
        self.assertEqual(df["farm_coin"].iloc[399], "HYPE")


class TestSimulate(unittest.TestCase):
    def test_funding_accrual_and_fees_hand_computed(self):
        # Open HYPE at bar 0, hold 10 bars at +0.0001/hr, close at
        # bar 10 (window-end close adds the second $5.40 only if
        # still open — here the close action fires, so exactly two
        # open/close charges). Funding = 10 x $10,000 x 0.0001 = $10.
        n = 20
        rows = {
            "t": (BASE_T + np.arange(n) * HOUR).astype("int64"),
            "fund_BTC": np.zeros(n),
            "fund_ETH": np.zeros(n),
            "fund_HYPE": np.full(n, 0.0001),
            "farm_coin": ["HYPE"] * 11 + [None] * 9,
            "farm_action": (
                ["open"] + ["hold"] * 9 + ["close"] + ["flat"] * 9
            ),
        }
        simulate, _ = _load_simulate()
        res = simulate(pd.DataFrame(rows))
        # Funding accrues on bars 1..10 (held entering each): 10 bars.
        self.assertAlmostEqual(res["funding_earned_usd"], 10.0, places=9)
        self.assertAlmostEqual(res["fees_usd"], 10.80, places=9)
        self.assertAlmostEqual(res["net_usd"], -0.80, places=9)
        self.assertEqual(res["opens"], 1)
        self.assertEqual(res["closes"], 1)
        self.assertEqual(res["switches"], 0)
        self.assertEqual(res["invested_hours"], 10)
        self.assertEqual(res["per_coin"]["HYPE"]["hours"], 10)

    def test_window_end_close_charged(self):
        n = 5
        rows = {
            "t": (BASE_T + np.arange(n) * HOUR).astype("int64"),
            "fund_BTC": np.zeros(n),
            "fund_ETH": np.zeros(n),
            "fund_HYPE": np.zeros(n),
            "farm_coin": ["BTC"] * 5,
            "farm_action": ["open"] + ["hold"] * 4,
        }
        simulate, _ = _load_simulate()
        res = simulate(pd.DataFrame(rows))
        # Open $5.40 + window-end close $5.40.
        self.assertAlmostEqual(res["fees_usd"], 10.80, places=9)
        self.assertEqual(res["closes"], 1)

    def test_zero_trades_when_never_gated(self):
        n = 50
        rows = {
            "t": (BASE_T + np.arange(n) * HOUR).astype("int64"),
            "fund_BTC": np.full(n, 0.00001),
            "fund_ETH": np.full(n, 0.00001),
            "fund_HYPE": np.full(n, 0.00001),
            "farm_coin": [None] * n,
            "farm_action": ["flat"] * n,
        }
        simulate, _ = _load_simulate()
        res = simulate(pd.DataFrame(rows))
        self.assertEqual(res["opens"], 0)
        self.assertEqual(res["net_usd"], 0.0)
        self.assertEqual(res["apr_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
