"""Check the dashboard against dated observations and synthetic edge cases."""
import copy
import csv
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import productivity as p
import build
import publication


class Dashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/data.json").read_text())
        cls.today = dt.date.fromisoformat(cls.data["asOf"])
        cls.result = p.model(cls.data, cls.today)
        cls.oph = p.read_series(cls.data["series"]["oph"])

    def test_annual_growth_uses_exact_four_quarter_endpoints(self):
        s = self.oph
        a = self.result["annualGrowth"]
        self.assertEqual(self.result["productivity"]["labels"], [p.label(i) for i in sorted(s)])
        self.assertEqual(self.result["productivity"]["levels"], [s[i] for i in sorted(s)])
        self.assertEqual(len(a["rates"]), len(s)-4)
        for i in range(min(s)+4, max(s)+1):
            self.assertAlmostEqual(a["rates"][p.label(i)], 100*(s[i]/s[i-4]-1))
        self.assertEqual(a["end"], p.label(max(s)))
        self.assertEqual(a["priorEnd"], p.label(max(s)-4))
        self.assertAlmostEqual(a["current"], self.result["horizons"][0]["current"])
        self.assertAlmostEqual(a["prior"], p.annual(s, max(s)-8, max(s)-4))
        self.assertAlmostEqual(a["difference"], a["current"]-a["prior"])

    def test_year_ago_revision_moves_both_years(self):
        d = copy.deepcopy(self.data)
        d["series"]["oph"]["values"][-5] *= 1.01
        new = p.model(d, self.today)["annualGrowth"]
        old = self.result["annualGrowth"]
        self.assertGreater(new["prior"], old["prior"])
        self.assertLess(new["current"], old["current"])

    def test_growth(self):
        s = {i: 110 * (1.025 ** (i/4)) for i in range(24)}
        self.assertAlmostEqual(p.annual(s, 0, 11), 2.5)
        self.assertAlmostEqual(p.change(s, 0, 4), 2.5)
        self.assertAlmostEqual(p.change(s, 0, 8), 5.0625)
        with self.assertRaises(ValueError):
            p.annual(s, 4, 4)
        del s[7]
        with self.assertRaises(ValueError):
            p.history(s)

    def test_equal_length_trailing_and_prior_windows(self):
        s, last = self.oph, max(self.oph)
        rows = self.result["horizons"]
        self.assertEqual([r["years"] for r in rows], [1, 3, 5, 10, 20])
        for row in rows:
            years = row["years"]
            start, previous = last - 4*years, last - 8*years
            self.assertEqual(row["priorStart"], p.label(previous))
            self.assertEqual(row["start"], p.label(start))
            self.assertEqual(row["end"], p.label(last))
            self.assertAlmostEqual((1+row["current"]/100)**years, s[last]/s[start])
            self.assertAlmostEqual((1+row["prior"]/100)**years, s[start]/s[previous])
        # Two three-year windows require 25 quarterly index readings.
        levels = {i: 100+i for i in range(25)}
        self.assertEqual([r["years"] for r in p.horizons(levels)], [1, 3])
        del levels[0]
        self.assertEqual([r["years"] for r in p.horizons(levels)], [1])

    def test_complete_months(self):
        res = p.read_series(dict(id="test", freq="M", start="2023-12", values=[98, 1, 2, 3, 5, None, 6, 1, 1]))
        self.assertEqual(res, {2024*4: 2.0})

    def test_survey_alignment(self):
        wave = dict(id="test", freq="X", dates=["2026-07-01"], values=[14])
        self.assertEqual(p.read_series(wave), {p.qnum("2026Q3"):14})
        for date in ["2026-09-01", "2026-07-01"]:
            with self.assertRaises(ValueError):
                p.read_series({**wave, "dates":wave["dates"]+[date], "values":[1,2]})

    def test_missing_survey_wave_preserves_calendar_and_official_growth(self):
        d = copy.deepcopy(self.data)
        for k, value in (("ai_use_work", 41), ("ai_daily_work", 14)):
            d["series"][k].update(freq="X", dates=["2022-07-01", "2022-10-01", "2023-04-01", "2023-07-01", "2023-10-01"],
                                  values=[value-2, None, value-1, value, value])
        updated = p.model(d, self.today)
        self.assertEqual(updated["adoption"]["use"]["yoy"], [None, None])
        self.assertEqual(updated["adoption"]["use"]["series"][0], [39, None, None, 40, 41, 41])
        self.assertEqual(updated["adoption"]["saved"], self.result["adoption"]["saved"])
        self.assertEqual(updated["annualGrowth"], self.result["annualGrowth"])
        d["series"]["ai_daily_work"]["values"][-1] = 100
        d["series"]["ai_use_work"]["values"][-1] = 50
        with self.assertRaises(ValueError):
            p.model(d, self.today)

    def test_industry_activity_and_survey_have_independent_clocks(self):
        s = {}
        names = sorted(name for _, _, name in p.INDUSTRIES)
        for j, (key, idx, _) in enumerate(p.INDUSTRIES):
            s["va_"+key] = {q: 100+2*q for q in range(13)}
            s["hrs_"+key] = {q: 100+q for q in range(13)}
            s[f"ai_ind_{idx}"] = {q: 30+j+q for q in range(14)}
        del s["va_mfg"][12]
        r = p.industry(s)
        self.assertEqual((r["end"], r["prior"]), (p.label(11), p.label(7)))
        self.assertEqual((r["surveyEnd"], r["surveyPrior"]), (p.label(13), p.label(9)))
        self.assertEqual([row[0] for row in r["rows"]], names)
        self.assertEqual([row[0] for row in r["use"]], names)
        for _, now, old, va, hr in r["rows"]:
            self.assertAlmostEqual(now, 100*((122/111)/(114/107)-1))
            self.assertAlmostEqual(old, 100*((114/107)/(106/103)-1))
            self.assertAlmostEqual(va, 100*(122/114-1))
            self.assertAlmostEqual(hr, 100*(111/107-1))
        del s["ai_ind_9"][13]
        lag = p.industry(s)
        self.assertEqual(lag["rows"], r["rows"])
        self.assertEqual(lag["surveyEnd"], p.label(12))
        for j, (_, _, name) in enumerate(p.INDUSTRIES):
            self.assertIn([name, 42+j, 38+j], lag["use"])

    def test_late_industry_does_not_change_national_data(self):
        d = copy.deepcopy(self.data)
        d["series"]["va_mfg"]["values"].pop()
        r = p.model(d, self.today)
        self.assertEqual(len(r["sectors"]["rows"]), 6)
        self.assertEqual(r["sectors"]["use"], self.result["sectors"]["use"])
        self.assertEqual(r["annualGrowth"], self.result["annualGrowth"])
        self.assertEqual(r["horizons"], self.result["horizons"])

    def test_reconciles_both_growth_accounting_periods(self):
        self.assertTrue(self.result["coherent"])
        components = self.data["tfp"]["components"]
        end = p.qnum(components[-1][0])
        self.assertEqual(set(self.result["drivers"]), {str(y) for y in p.HORIZONS})
        for key, r in self.result["drivers"].items():
            n = 4*int(key)
            self.assertEqual((r["start"], r["end"]), (p.label(end-n+1), p.label(end)))
            self.assertEqual((r["priorStart"], r["priorEnd"]), (p.label(end-2*n+1), p.label(end-n)))
            for j, col, window in ((1, "total", components[-n:]), (2, "prior", components[-2*n:-n])):
                self.assertAlmostEqual(r[col], sum(obs[1] for obs in window)/n)
                self.assertAlmostEqual(sum(row[j] for row in r["rows"]), r[col], delta=.005)
                for field, row in enumerate(r["rows"], 2):
                    self.assertAlmostEqual(row[j], sum(obs[field] for obs in window)/n)
                    self.assertAlmostEqual(row[3], row[1]-row[2])
            self.assertAlmostEqual(sum(row[3] for row in r["rows"]), r["total"]-r["prior"], delta=.005)
        bad = copy.deepcopy(components)
        bad[-1][4] += 5
        with self.assertRaises(ValueError):
            p.drivers(bad)

    def test_mixed_vintages(self):
        d = copy.deepcopy(self.data)
        output = d["series"]["output_nfb"]
        # Revise an interior quarter without touching either endpoint.
        output["values"][len(output["values"])//2] *= 1.01
        bad = p.model(d, self.today)
        self.assertFalse(bad["coherent"])
        self.assertIn("do not yet reconcile", build.render(bad, build.summarize(bad)))
        d = copy.deepcopy(self.data)
        # Simulate the official index lagging the component releases.
        limit = min(max(p.read_series(d["series"][k])) for k in ("oph", "output_nfb", "hours_nfb")) - 1
        oph = d["series"]["oph"]
        oph["values"] = oph["values"][:limit-p.qnum(oph["start"])+1]
        r = p.model(d, self.today)
        self.assertTrue(r["coherent"])
        self.assertEqual(r["compare"]["inputs"]["end"], r["annualGrowth"]["end"])
        output, hours = r["compare"]["inputs"]["levels"]
        self.assertAlmostEqual(100*((output[-1]/output[-5])/(hours[-1]/hours[-5])-1),
                               r["annualGrowth"]["current"], delta=.05)

    def test_view_data(self):
        for key, series in (("adoption", "series"), ("compare", "levels")):
            for r in self.result[key].values():
                for values in r[series]:
                    self.assertEqual(len(r["labels"]), len(values))
                self.assertEqual(r["labels"][-1], r["end"])
        self.assertEqual(len(self.result["sources"]), 29)
        html = build.render(self.result, build.summarize(self.result))
        self.assertNotIn("@@", html)
        self.assertIn("Output per hour", html)
        self.assertNotIn("NaN", html)

    def test_homepage_and_fallback_follow_the_official_series(self):
        f = build.summarize(self.result)
        a = self.result["annualGrowth"]
        self.assertNotIn("verdict", f)
        self.assertEqual(f["fourQuarterGrowth"], a["current"])
        self.assertEqual(f["priorFourQuarterGrowth"], a["prior"])
        self.assertEqual(f["adjustedTFPContribution4Q"], self.result["drivers"]["1"]["rows"][3][1])
        expected = f'{a["current"]:.2f}%'
        self.assertIn(expected, build.fallback(self.result))
        value, _, period, chart = publication.preview_ai(f, self.data["series"]["oph"])
        self.assertEqual(value, expected)
        self.assertIn(a["end"], period)
        self.assertEqual(chart.count("<polyline"), 1)
        self.assertNotIn("stroke-dasharray", chart)

    def test_new_log_keeps_original_readings_and_replaces_same_day(self):
        f = build.summarize(self.result)
        old = (self.today-dt.timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "DATA", Path(tmp)):
            archive = Path(tmp) / "productivity-history.csv"
            original = b"snapshot,pace,baseline,gap\n2000-01-01,0,0,0\n"
            archive.write_bytes(original)
            build.history(f)
            build.history({**f, "snapshot": old})
            build.history({**f, "fourQuarterGrowth": 2.3456789})
            self.assertEqual(archive.read_bytes(), original)
            with (Path(tmp) / "productivity-readings.csv").open() as fp:
                rows = list(csv.DictReader(fp))
            self.assertEqual([r["snapshot"] for r in rows], [old, f["snapshot"]])
            self.assertNotIn("pace", rows[0])
            self.assertEqual(float(rows[0]["fourQuarterGrowth"]), round(f["fourQuarterGrowth"], 6))
            self.assertEqual(float(rows[1]["fourQuarterGrowth"]), 2.345679)

    def test_pace_answer_follows_the_rule(self):
        r = self.result["pace"]
        s, end = self.oph, max(self.oph)
        self.assertAlmostEqual(r["baseline"], p.annual(s, p.qnum("2007Q4"), p.qnum("2019Q4")))
        self.assertAlmostEqual(r["cycle"], p.annual(s, p.qnum("2019Q4"), end))
        self.assertAlmostEqual(r["ai"], p.annual(s, p.qnum("2022Q4"), end))
        self.assertAlmostEqual(r["baselines"][0][1], r["baseline"])
        self.assertAlmostEqual(r["cycles"][-1][1], r["baseline"])
        steady = {q: 100*1.015**((q-min(s))/4) for q in s}
        def after_2019(rate):
            b = p.BASELINE[1]
            return {q: v if q <= b else steady[b]*(1+rate)**((q-b)/4) for q, v in steady.items()}
        for rate, answer in ((.03, "Yes"), (.016, "Unclear"), (.005, "No")):
            result = p.pace(after_2019(rate))
            self.assertEqual(result["answer"], answer)
            build.pace_section({"pace": result})

    def test_cycles_join_at_shared_peaks(self):
        for (_, _, end), (_, start, _) in zip(p.CYCLES, p.CYCLES[1:]):
            self.assertEqual(end, start)
        self.assertEqual(p.qnum(p.CYCLES[-1][2]), p.BASELINE[1])

    def test_margin_of_error(self):
        self.assertAlmostEqual(p.margin_of_error([2]*8, [1]*8), 0)
        # With no lags this is two ordinary standard errors using population variances.
        self.assertAlmostEqual(p.margin_of_error([1, 3], [0, 4], lags=0), 2*(1/2+4/2)**.5)

    def test_accounting_changes_sum_to_the_total(self):
        r = self.result["accounting"]
        for rows in r["periods"].values():
            total, *parts = rows
            for column in (1, 2, 3):
                self.assertAlmostEqual(sum(row[column] for row in parts), total[column], delta=.01)
        quarters = sum(n for _, _, n in r["years"])
        self.assertEqual(quarters, p.qnum(self.data["tfp"]["components"][-1][0])-p.AI_START)
        self.assertAlmostEqual(sum(v*n for _, v, n in r["years"])/quarters, r["rows"][-1][2])

    def test_industries_are_compared_with_their_own_past(self):
        s = {k: p.read_series(self.data["series"][k]) for k in p.NAMES if k != "tfp"}
        r = self.result["industries"]
        self.assertEqual(len(r["rows"]), 6)
        self.assertEqual([x[1] for x in r["rows"]], sorted((x[1] for x in r["rows"]), reverse=True))
        info = next(x for x in r["rows"] if x[0] == "Information")
        ratio = {q: s["va_info"][q]/s["hrs_info"][q] for q in s["va_info"].keys() & s["hrs_info"].keys()}
        end = p.qnum(r["end"][3:]+r["end"][:2])
        self.assertAlmostEqual(info[2], p.annual(ratio, *p.BASELINE))
        self.assertAlmostEqual(info[3], p.annual(ratio, p.AI_START, end))
        self.assertAlmostEqual(info[4], info[3]-info[2])

    def test_page_leads_with_two_answers_and_drops_usage_tracking(self):
        html = build.render(self.result, build.summarize(self.result))
        review = json.loads((ROOT / "site/attribution.json").read_text())
        dt.date.fromisoformat(review["reviewed"])
        self.assertIn(f'<strong>{self.result["pace"]["answer"]}</strong>', html)
        self.assertIn(f'<strong>{review["answer"]}</strong>', html)
        self.assertNotIn("source-ai_use_work", html)
        self.assertNotIn('"adoption"', html)
        self.assertTrue(all(x["url"].startswith("https://") for x in review["studies"]))

    def test_outage(self):
        d = copy.deepcopy(self.data)
        d["intake"] = dict(checked=str(self.today), sources=dict(oph=dict(status="retained")))
        r = p.model(d, self.today + dt.timedelta(days=10))
        self.assertEqual(r["sources"]["oph"]["state"], "Prior data")
        self.assertIn("delayed checks or older data", build.render(r, build.summarize(r)))


if __name__ == "__main__":
    unittest.main()
