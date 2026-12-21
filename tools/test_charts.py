"""Editorial chart contract and build integration. No network or browser required."""
import json
import unittest

import essay_charts as charts


def spec(slug):
    return json.loads((charts.ROOT / "charts" / (slug+".json")).read_text(encoding="utf-8"))


class EditorialFigures(unittest.TestCase):
    def test_build_all_chart_definitions(self):
        for path in (charts.ROOT / "charts").glob("*.json"):
            with self.subTest(slug=path.stem):
                figure = charts.expand(f"<!-- chart:{path.stem} -->")
                self.assertIn('<figure class="ec" id="figure-1"', figure)
                self.assertIn('class="ec-credit"', figure)
                self.assertIn('class="press-zoom" type="button" hidden', figure)
                self.assertNotIn("<!-- chart:", figure)

    def test_essay_sequences(self):
        for path, keys in [
            ("japan-poor/body.html", ["japan-poland", "income", "exports"]),
            ("china/index.html", ["china-trade"]),
            ("spillover/body.html", ["setser"]),
        ]:
            essay = (charts.ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(charts.MARKER.findall(essay)[:len(keys)], keys)
            page = charts.expand(essay)
            for n, key in enumerate(keys, start=1):
                self.assertIn(f'id="figure-{n}"', page)
                self.assertIn(charts.esc(spec(key)["title"]), page)

    def test_original_geometry_and_estimate(self):
        d = spec("japan-poland")
        html = charts.render(d, 1)
        for row in d["series"].values():
            self.assertIn('points="'+row["points"]+'"', html)
            for col in ("start1990", "end2026"):
                self.assertIn(f"${row[col]:,}", html)
        self.assertIn("2026 est.", html)

    def test_values_gaps_and_baseline_are_visible_without_js(self):
        d = spec("income")
        html = charts.render(d, 1)
        for name, value, gap in d["rows"]:
            self.assertIn(f">{name}</th>", html)
            self.assertIn(f">${value:,}</td>", html)
            self.assertIn("Base" if name == "Japan" else gap, html)
        self.assertEqual(html.count('class="ec-ref"'), 1)
        self.assertEqual(html.count('class="ec-est"'), 1)
        self.assertIn('width:100%', html)

    def test_paired_values_and_window_are_visible(self):
        d = spec("exports")
        html = charts.render(d, 1)
        for year, a, b in d["rows"]:
            self.assertIn(f">{year}</span>", html)
            for value in [a,b]:
                self.assertIn(f">{value:.1f}</b>", html)
        for label in d["changes"]:
            self.assertIn(label.split(": ")[-1], html)

    def test_line_table_covers_every_year_and_series(self):
        d = spec("china-trade")
        html = charts.render(d, 1)
        self.assertIn("Approximate annual values", html)
        for i, year in enumerate(d["years"]):
            row = html.split(f'scope="row">{year}</th>',1)[1].split("</tr>",1)[0]
            for data in d["series"].values():
                value = f"{data[i]:+.1f}%" if data[i] else "0.0%"
                self.assertIn(">"+value.replace("-","−")+"</td>", row)

    def test_validation(self):
        for patch in [
            {"source":""}, {"years":[2018,2020]}, {"low":0},
            {"high":20}, {"step":0}, {"series":{"Imports":[1]}},
            {"series":{"Exports":[float("nan")]*8}}, {"note":""},
            {"credit":"Brad Setser", "url":"javascript:void(0)"},
        ]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                charts.render({**spec("china-trade"), **patch},1)
        with self.assertRaises(ValueError):
            charts.render({**spec("exports"),"maximum":150},1)
        with self.assertRaises(ValueError):
            charts.render({**spec("income"),"baseline":"Poland"},1)
        for marker in ("<!-- chart:../foo -->","<!-- chart:missing-chart-file -->"):
            with self.assertRaises(ValueError):
                charts.expand(marker)

    def test_copy_is_escaped(self):
        html = charts.render({**spec("china-trade"),"title":"<em> & <b>"},1)
        self.assertIn("&lt;em&gt; &amp; &lt;b&gt;",html)
        self.assertNotIn("<em>", html)

