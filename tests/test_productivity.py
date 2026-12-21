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

    def test_annual_growth_uses_exact_four_quarter_endpoints(self):
        s = p.read_series(self.data['series']['oph'])
        a = self.result['annualGrowth']
        for i in range(p.OLD[1], max(s)+1):
            self.assertAlmostEqual(a['rates'][p.label(i)], 100*(s[i]/s[i-4]-1))
        self.assertEqual(a['priorEnd'],p.label(max(s)-4))
        self.assertAlmostEqual(a['current'],self.result['trends']['year-base']['rate'])
        self.assertAlmostEqual(a['prior'],p.annual(s, max(s)-8, max(s)-4))
        self.assertAlmostEqual(a['difference'],a['current']-a['prior'])

    def test_year_ago_revision_moves_both_years(self):
        d = copy.deepcopy(self.data)
        d['series']['oph']['values'][-5] *= 1.01
        new = p.model(d, self.today)['annualGrowth']
        old = self.result['annualGrowth']
        self.assertGreater(new['prior'], old['prior'])
        self.assertLess(new['current'], old['current'])

    def test_utilization_in_both_periods(self):
        for driver in self.result['drivers'].values():
            kept = [r for r in driver['rows'] if r[0] != 'Utilization']
            adjusted = driver['excludingUtilization']
            for j,col in enumerate(('current','benchmark','gap'),1):
                self.assertAlmostEqual(adjusted[col], sum(x[j] for x in kept),delta=.005)
            self.assertAlmostEqual(adjusted['current']-adjusted['benchmark'],adjusted['gap'])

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

    def test_compounded_level_gap(self):
        # 21% total growth vs 10% implies a level 10% above trend, not 11%.
        levels = {0: 100, 1: 110, 2: 121, 3: 121, 4: 146.41}
        r = p.pace(levels, 3, 4, (0, 2, "test"))
        self.assertAlmostEqual(r["levelGap"], 10)
        for r in self.result["trends"].values():
            actual, projected = [100 + path[-1] for path in r["series"]]
            self.assertAlmostEqual(r["levelGap"], 100 * (actual / projected - 1), places=5)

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
        self.assertEqual(set(self.result["drivers"]), set(self.result["trends"]))
        for key, r in self.result["drivers"].items():
            self.assertEqual(r["era"], self.result["trends"][key]["era"])
            self.assertAlmostEqual(sum(row[1] for row in r["rows"]), r["total"], delta=.005)
            self.assertAlmostEqual(sum(row[2] for row in r["rows"]), r["old"], delta=.005)
            self.assertAlmostEqual(sum(row[3] for row in r["rows"]), r["total"] - r["old"], delta=.005)
        bad = copy.deepcopy(self.data["tfp"]["components"])
        bad[-1][4] += 5
        with self.assertRaises(ValueError):
            p.drivers(bad)

    def test_mixed_vintages(self):
        d = copy.deepcopy(self.data)
        output = d["series"]["output_nfb"]
        # Revise an interior quarter without touching either default endpoint.
        output["values"][p.qnum("2022Q2") - p.qnum(output["start"])] *= 1.01
        self.assertFalse(p.model(d, self.today)["coherent"])
        d = copy.deepcopy(self.data)
        d["series"]["oph"]["values"].pop()
        r = p.model(d, self.today)
        self.assertTrue(r["coherent"])
        self.assertEqual(r["compare"]["inputs-year"]["end"], r["trends"]["year-base"]["end"])
        self.assertEqual(r["compare"]["inputs-year"]["productivity"], r["trends"]["year-base"]["rate"])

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
        self.assertIn('delayed checks or older data', build.render(r, build.summarize(r)))


if __name__ == "__main__":
    unittest.main()
