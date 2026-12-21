"""Preserve the published observations independently of the chart design.

These fixtures come from the original essay SVGs, JavaScript and credited
PNG. Change them only for an intentional, verified correction to the data.
"""
from hashlib import sha256
import json
from pathlib import Path
import unittest


SITE = Path(__file__).resolve().parents[1] / "site" / "imbalance"


def chart(name):
    return json.loads((SITE / "charts" / f"{name}.json").read_text(encoding="utf-8"))


class EssayChartHistory(unittest.TestCase):
    def test_gdp_geometry_and_labeled_endpoints(self):
        # Only the endpoints had exact dollar labels. Keep the original
        # annual SVG coordinates instead of inferring false precision.
        series = chart("japan-poland")["series"]
        expected = {
            "Japan": (19840, 59710, "986d25c2da158a112ff01f0b2f0f1658f78b9018ed40e45e857a569c5eeed0dd"),
            "Poland": (6730, 60050, "abb646de15c99d4f088e3325c49517ea570c5edf96962e428d7efecb0a3720f1"),
        }
        self.assertEqual(series.keys(), expected.keys())
        for country, (start, end, digest) in expected.items():
            with self.subTest(country=country):
                line = series[country]
                self.assertEqual((line["start1990"], line["end2026"]), (start, end))
                points = line["points"]
                if isinstance(points, str):
                    points = [pair.split(",") for pair in points.split()]
                pairs = [[float(x), float(y)] for x, y in points]
                self.assertEqual(len(pairs), 37)
                encoded = json.dumps(pairs, separators=(",", ":")).encode()
                self.assertEqual(sha256(encoded).hexdigest(), digest)

    def test_us_benchmark_october_2026(self):
        # IMF.RES/WEO 9.0.0, PPPPC annual, 1990–2026, in source precision.
        d = chart("japan-us-benchmark")
        self.assertEqual(d["columns"], ["Year", "United States", "Japan", "Poland"])
        raw = json.dumps(d["rows"], separators=(",",":")).encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         "77982707322bdea2b6ad5370620a903a3b49b4f1cb344e13c99410311d3c835a")

    def test_income_values_estimate_and_gaps(self):
        self.assertEqual(chart("income")["rows"], [
            ["United States", 46625, "+119%"], ["Germany", 35537, "+67%"],
            ["Mississippi (est.)", 32600, "+53%"], ["South Korea", 31882, "+50%"],
            ["Slovenia", 28698, "+35%"], ["Italy", 27949, "+31%"],
            ["Spain", 26630, "+25%"], ["Estonia", 26075, "+23%"],
            ["Poland", 24264, "+14%"], ["Czech Republic", 23802, "+12%"],
            ["Japan", 21282, "baseline"], ["Lithuania", 20856, "−2%"],
            ["Croatia", 19680, "−8%"], ["Portugal", 19147, "−10%"], ["Greece", 16774, "−21%"],
        ])

    def test_export_indices_and_comparison_window(self):
        data = chart("exports")
        self.assertEqual(data["rows"], [[2020, 100, 100], [2021, 121.5, 110.7], [2024, 156.6, 102.9]])
        self.assertEqual(data["changes"], ["2021 to 2024", "Export value: +28.9%", "Export volume: −7.0%"])

    def test_china_approximate_series(self):
        data = chart("china-trade")
        self.assertEqual(data["years"], list(range(2019, 2027)))
        self.assertEqual(data["series"], {
            "Exports": [0, -2.2, 14.6, 12.9, 16.2, 29.6, 38.8, 49.1],
            "World trade": [0, 1.8, 12.5, 15.3, 14.9, 18.4, 23.6, 29.0],
            "Chinese domestic demand": [0, 1.5, 8.5, 11.3, 17.3, 20.8, 24.2, 24.2],
            "Imports": [0, 0.7, 7.5, 0.1, 2.3, 3.7, 3.8, 7.7],
        })

    def test_setser_original_image(self):
        data = chart("setser")
        self.assertEqual(data["asset"], "assets/china-trade-volumes-setser.png")
        digest = "ce5ea843d7da9cb92741a19475c46b085d6fa817a4faa7e34854095e56a1cd2d"
        self.assertEqual(data["sha256"], digest)
        self.assertEqual(sha256((SITE / data["asset"]).read_bytes()).hexdigest(), digest)
