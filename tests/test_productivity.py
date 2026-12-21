"""End-to-end calculations against the current dated inputs and synthetic edge cases."""
import copy
import datetime as dt
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import productivity as p
import build


class Dashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/data.json").read_text())
        cls.today = dt.date.fromisoformat(cls.data["asOf"])
        cls.result = p.model(cls.data, cls.today)

    def test_growth(self):
        s = {i: 110 * (1.025 ** (i/4)) for i in range(24)}
        self.assertAlmostEqual(p.annual(s, 0, 11), 2.5)
        self.assertAlmostEqual(p.change(s, 0, 4), 2.5)
        self.assertAlmostEqual(p.change(s, 0, 8), 5.0625)
        with self.assertRaises(ValueError):
            p.annual(s, 4, 4)

    def test_windows(self):
        s = {i: 100+i for i in range(86)}
        a = p.pace(s, 73, 84, (0, 64, "comparison"))
        self.assertEqual(len(a["history"]), 54)
        self.assertEqual(a["faster"], 54)
        self.assertEqual(a["series"][0][0], 0)
        self.assertEqual(a["series"][1][0], 0)
        self.assertFalse(p.pace(s, 0, 84, (0, 64, "comparison"))["history"])

    def test_complete_months(self):
        res = p.read_series(dict(id="test", freq="M", start="2023-12", values=[98, 1, 2, 3, 5, None, 6, 1, 1]))
        self.assertEqual(res, {2024*4: 2.0})

    def test_survey_alignment(self):
        wave = dict(id="test", freq="X", dates=["2026-07-01"], values=[14])
        self.assertEqual(p.read_series(wave), {p.qnum("2026Q3"):14})
        for date in ["2026-09-01", "2026-07-01"]:
            with self.assertRaises(ValueError):
                p.read_series({**wave, "dates":wave["dates"]+[date], "values":[1,2]})

    def test_late_industry(self):
        d = copy.deepcopy(self.data)
        s = d["series"]["va_mfg"]
        s["values"] = s["values"][:-1]
        r = p.model(d, self.today)
        self.assertEqual(len(r["sectors"]["rows"]), 6)
        self.assertLessEqual(r["sectors"]["end"][3:], self.result["sectors"]["end"][3:])
        self.assertEqual(r["trends"], self.result["trends"])

    def test_reconciles(self):
        self.assertTrue(self.result["coherent"])
        for r in self.result["drivers"].values():
            self.assertAlmostEqual(sum(row[1] for row in r["rows"]), r["total"], delta=.005)
        bad = copy.deepcopy(self.data["tfp"]["components"])
        bad[-1][4] += 5
        with self.assertRaises(ValueError):
            p.drivers(bad)

    def test_view_data(self):
        for key in ("trends", "adoption", "compare"):
            for r in self.result[key].values():
                for values in r["series"]:
                    self.assertEqual(len(r["labels"]), len(values))
                self.assertEqual(r["labels"][-1], r["end"])
        for r in self.result["trends"].values():
            self.assertAlmostEqual((1+r["rate"]/100)**(r["length"]/4), 1+r["series"][0][-1]/100)
        self.assertEqual(len(self.result["sources"]), 29)
        html = build.render(self.result, build.summarize(self.result))
        self.assertNotIn("@@", html)
        self.assertIn("Output per hour", html)
        self.assertNotIn("NaN", html)

    def test_outage(self):
        d = copy.deepcopy(self.data)
        d["intake"] = dict(checked=str(self.today), sources=dict(oph=dict(status="retained")))
        r = p.model(d, self.today + dt.timedelta(days=10))
        self.assertEqual(r["sources"]["oph"]["state"], "Prior data")
        self.assertIn('class="warning"', build.render(r, build.summarize(r)))


if __name__ == "__main__":
    unittest.main()
