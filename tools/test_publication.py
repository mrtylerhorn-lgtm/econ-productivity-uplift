"""Guard against misleading homepage summaries when one source lags."""
import unittest

from publication import preview_world, preview_clock


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.countries = {
            str(i): {"name": f"Country {i}", "items": {"gdp": {"data": {"2025-Q1": i}}}}
            for i in range(10)
        }
        self.countries["EU"] = {"name": "EU", "items": {"gdp": {"data": {"2025-Q1": 15}}}}

    def test_leader_uses_common_quarter_and_excludes_eu(self):
        self.countries["0"]["items"]["gdp"]["data"]["2025-Q2"] = 24
        value, title, period, svg = preview_world(self.countries)
        self.assertEqual(value, "9.0%")
        self.assertIn("Country 9", title)
        self.assertIn("Q1 2025", period)
        self.assertEqual(svg.count("<rect"), 10)

    def test_no_shared_quarter_omits_growth_ranking(self):
        self.countries["0"]["items"]["gdp"]["data"] = {"2025-Q2": 26}
        self.assertEqual(preview_world(self.countries)[-1], "")

    def test_ties_dont_claim_single_leader(self):
        self.countries["0"]["items"]["gdp"]["data"]["2025-Q1"] = 9
        self.assertNotIn("leads", preview_world(self.countries)[1])

    def test_clock_requires_ten_episodes_for_average(self):
        stats = {"spells": 9, "mean": 2.4}
        d = {"current": {"z": "11"}, "latest_month": "2025-01",
             "zones": {"11": {"name": "Middle"}},
             "outcomes": {"all": {"12": {"11": stats, "all": {"mean": 12.9}}}}}
        self.assertNotIn("%", preview_clock(d)[1])
        stats["spells"] = 10
        self.assertIn("+2.4%", preview_clock(d)[1])
        self.assertIn("+12.9% across all months", preview_clock(d)[1])
        stats["mean"] = None
        self.assertNotIn("%", preview_clock(d)[1])
