"""Tests for the orchestrator package (ledger, plan, volume picker)."""

import tempfile
import unittest
from pathlib import Path

from orchestrator import ledger, plan

LEDGER_TEMPLATE = """# AGENTS.md

Some standing notes.

<!-- experiment:append -->
"""

FIXTURE_RECORDS = [
    {
        "batch": "batch-a",
        "date": "2026-12-01",
        "commits": 65,
        "strategies": 11,
        "trades": 1859,
        "net_usd": -8811.90,
        "gross_usd": 5475.22,
        "fees_usd": 14287.11,
        "pf": 0.91,
        "winners": "hammer, vwap_reclaim",
        "losers": "outside_bar, engulfing",
        "verdict": "Fee-story batch; hammer a genuine winner.",
    },
    {
        "batch": "batch-b",
        "date": "2026-12-02",
        "commits": 38,
        "strategies": 6,
        "trades": 8195,
        "net_usd": -63858.04,
        "gross_usd": -12806.31,
        "fees_usd": 51051.73,
        "pf": 0.75,
        "winners": "",
        "losers": "zscore_mean_reversion, williams_r, cci_system",
        "verdict": "All losers, negative even before fees.",
    },
    {
        "batch": "batch-c",
        "date": "2026-12-03",
        "commits": 76,
        "strategies": 12,
        "trades": 100,
        "net_usd": 250.0,
        "gross_usd": 900.0,
        "fees_usd": 650.0,
        "pf": 1.40,
        "winners": "day_of_week_effect",
        "losers": "obv_system",
        "verdict": "Net positive on the calendar effect.",
    },
]


class LedgerRoundTripTests(unittest.TestCase):
    def test_append_then_parse_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            path.write_text(LEDGER_TEMPLATE, encoding="utf-8")
            for record in FIXTURE_RECORDS:
                ledger.append_record(path, record)

            text = path.read_text(encoding="utf-8")
            # Records land before the append marker, in order.
            self.assertLess(text.index("id=batch-a"), text.index("id=batch-b"))
            self.assertLess(text.index("id=batch-b"),
                            text.index("<!-- experiment:append -->"))

            parsed = ledger.load_records(path)
            self.assertEqual(len(parsed), 3)
            first = parsed[0]
            self.assertEqual(first["batch"], "batch-a")
            self.assertEqual(first["commits"], 65)
            self.assertIsInstance(first["commits"], int)
            self.assertAlmostEqual(first["net_usd"], -8811.90)
            self.assertIsInstance(first["net_usd"], float)
            self.assertEqual(first["winners"], "hammer, vwap_reclaim")
            self.assertEqual(first["verdict"],
                             "Fee-story batch; hammer a genuine winner.")

    def test_parse_ignores_prose_outside_blocks(self):
        text = ("# notes\nbatch: not-a-record\n"
                + ledger.format_record(FIXTURE_RECORDS[2])
                + "\nverdict: also not a record\n")
        parsed = ledger.parse_records(text)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["batch"], "batch-c")


class SummarizeTests(unittest.TestCase):
    def test_summarize_math(self):
        stats = ledger.summarize(FIXTURE_RECORDS)
        self.assertEqual(stats["total_batches"], 3)
        self.assertAlmostEqual(stats["total_net_usd"],
                               -8811.90 - 63858.04 + 250.0)
        self.assertEqual(stats["total_trades"], 1859 + 8195 + 100)
        self.assertEqual(stats["net_positive_batches"], 1)

        self.assertEqual(stats["best_batch_by_net"]["batch"], "batch-c")
        self.assertEqual(stats["worst_batch_by_net"]["batch"], "batch-b")
        # Per-trade: batch-c +2.50, batch-a -4.74, batch-b -7.79.
        self.assertEqual(stats["best_batch_by_per_trade"]["batch"], "batch-c")
        self.assertAlmostEqual(
            stats["best_batch_by_per_trade"]["per_trade_usd"], 2.50)
        self.assertEqual(stats["worst_batch_by_per_trade"]["batch"], "batch-b")

        tallies = stats["strategy_tallies"]
        self.assertEqual(tallies["hammer"], {"wins": 1, "losses": 0})
        self.assertEqual(tallies["day_of_week_effect"],
                         {"wins": 1, "losses": 0})
        self.assertEqual(tallies["cci_system"], {"wins": 0, "losses": 1})
        self.assertEqual(tallies["obv_system"], {"wins": 0, "losses": 1})

    def test_summarize_empty(self):
        stats = ledger.summarize([])
        self.assertEqual(stats["total_batches"], 0)
        self.assertIsNone(stats["best_batch_by_net"])
        self.assertEqual(stats["strategy_tallies"], {})


class PlanTests(unittest.TestCase):
    def test_existing_slugs_are_hard_excluded(self):
        candidates = [
            {"slug": "hammer", "family": "candlestick_reversal",
             "mechanism": "hammer reversal"},
            {"slug": "brand_new_idea", "family": "calendar",
             "mechanism": "weekday effect"},
        ]
        ranked = plan.plan_next(FIXTURE_RECORDS, candidates)
        slugs = [item["slug"] for item in ranked]
        self.assertNotIn("hammer", slugs)  # already in the ledger
        self.assertIn("brand_new_idea", slugs)

        ranked = plan.plan_next([], candidates,
                                existing_slugs={"brand_new_idea"})
        self.assertEqual([i["slug"] for i in ranked], ["hammer"])

    def test_winner_family_beats_churn_family(self):
        records = [
            {
                "batch": "batch-x", "net_usd": -1000.0, "gross_usd": 500.0,
                "fees_usd": 1500.0, "trades": 900,
                "winners": "day_of_week_effect",
                "losers": "rsi_cross, obv_system",
            },
            {
                "batch": "batch-y", "net_usd": -2000.0, "gross_usd": 800.0,
                "fees_usd": 2800.0, "trades": 1500,
                "winners": "",
                "losers": "stochastic_crossover",
            },
        ]
        candidates = [
            {"slug": "fresh_oscillator_thing", "family": "oscillator",
             "mechanism": "zero-cross flips"},
            {"slug": "fresh_calendar_thing", "family": "calendar",
             "mechanism": "weekday seasonality"},
            {"slug": "fresh_neutral_thing", "family": "structure",
             "mechanism": "range breakout"},
        ]
        ranked = plan.plan_next(records, candidates)
        order = [item["slug"] for item in ranked]
        self.assertEqual(order[0], "fresh_calendar_thing")
        self.assertEqual(order[-1], "fresh_oscillator_thing")
        by_slug = {item["slug"]: item for item in ranked}
        self.assertGreater(by_slug["fresh_calendar_thing"]["score"],
                           by_slug["fresh_neutral_thing"]["score"])
        self.assertLess(by_slug["fresh_oscillator_thing"]["score"],
                        by_slug["fresh_neutral_thing"]["score"])
        for item in ranked:
            self.assertTrue(item["reason"])

    def test_near_duplicate_is_penalized(self):
        candidates = [
            {"slug": "hammer_v2", "family": "structure",
             "mechanism": "hammer again"},
            {"slug": "totally_fresh", "family": "structure",
             "mechanism": "new idea"},
        ]
        ranked = plan.plan_next(FIXTURE_RECORDS, candidates)
        by_slug = {item["slug"]: item for item in ranked}
        self.assertLess(by_slug["hammer_v2"]["score"],
                        by_slug["totally_fresh"]["score"])
        self.assertIn("near-duplicate", by_slug["hammer_v2"]["reason"])


class PickVolumeTests(unittest.TestCase):
    def assert_gap_rule(self, history):
        target = plan.pick_volume(history)
        self.assertGreaterEqual(target, 25)
        self.assertLessEqual(target, 90)
        for count in history[-3:]:
            self.assertGreaterEqual(abs(target - count), 12,
                                    f"target {target} too close to {count}")
        return target

    def test_gap_rule_over_histories(self):
        self.assert_gap_rule([65, 38, 76])   # batches 52-54
        self.assert_gap_rule([38, 76, 50])   # batches 53-55
        self.assert_gap_rule([76, 50, 72])   # batches 54-56
        self.assert_gap_rule([30])
        self.assert_gap_rule([90, 25])
        self.assert_gap_rule([])

    def test_deterministic(self):
        self.assertEqual(plan.pick_volume([65, 38, 76]),
                         plan.pick_volume([65, 38, 76]))


if __name__ == "__main__":
    unittest.main()
