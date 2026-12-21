import json
from pathlib import Path
import unittest
from unittest.mock import patch

import china_products as products


class ProductTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(__file__).resolve().parent
        path = next(p / 'china_products.json' for p in (directory, directory.parent / 'data')
                    if (p / 'china_products.json').exists())
        cls.data = json.loads(path.read_text())

    def test_accounting(self):
        self.assertEqual(self.data["rows"].keys(), self.data["urls"].keys())
        for key in ("rows", "ytd"):
            for period, row in self.data[key].items():
                for side in (0, 1):
                    total = sum(row[k][side] for k in products.SECTIONS)
                    self.assertAlmostEqual(total, row["total"][side], delta=0.0000061)
                    mfg = sum(row[k][side] for k in "5678") - row["68"][side]
                    self.assertAlmostEqual(mfg, row["manufactures"][side])
                    if "chips" in row:
                        self.assertEqual(len(self.data["chipUrls"][period]), 2)
                        self.assertTrue(0 <= row["chips"][side] <= row["77"][side])

    def test_periods(self):
        for key in ("rows", "ytd"):
            for year, last in ((2025, 12), (2026, 10)):
                for month in range(1, last + 1):
                    self.assertIn(f"{year}-{month:02d}", self.data[key])
        self.assertEqual(self.data["ytd"]["2026-10"]["chips"], [341.070313, 566.519555])
        self.assertEqual(self.data["ytd"]["2025-10"]["manufactures"], [2793.900694, 1122.491102])

    def test_failed_refresh_retains_old_data(self):
        with patch.object(products, "get", side_effect=OSError("offline")), self.assertLogs(products.__name__):
            self.assertEqual(products.update(self.data), self.data)
            with self.assertRaises(OSError):
                products.update({})

    def test_missing_month_link(self):
        url = self.data["urls"]["2026-10"]
        index = f'<option value="2026">2026</option><tr><td>{products.TITLES[""]}</td><td><a href={url}>Oct.</a></td></tr>'
        self.assertEqual(products.discover(index), {"2026-10": {"": url}})

    def test_currency(self):
        html = f'<tr><td>{products.TITLES["x"]},1-10.2025</td></tr><tr><td>RMB 10,000</td></tr>'
        with self.assertRaisesRegex(ValueError, "units"):
            products.page(html, "2025-10", "x")


if __name__ == "__main__":
    unittest.main()
