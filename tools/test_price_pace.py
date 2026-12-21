import unittest
from datetime import date
from unittest.mock import patch

from price_pace import _pace, augment

TODAY = date(2026, 12, 21)
IX = {f"{y}-{m:02d}": 100 * 1.03**(y-2015+(m-1)/12) * (1.015 if m == 11 else 1)
      for y in range(2015, 2027) for m in range(1, 13)}
ANNUAL = {p: 3 for p in IX if p >= "2016"}


class PricePace(unittest.TestCase):
    def test_seasonality_and_dates(self):
        result = _pace(IX, ANNUAL, TODAY)
        self.assertEqual(set(result.values()), {3})
        self.assertEqual((min(result), max(result)), ("2021-01", "2026-11"))
        self.assertEqual(_pace(dict(IX, **{"2026-11": 1}), ANNUAL, TODAY),
                         {p: v for p,v in result.items() if p < "2026-11"})

    def test_missing_month_and_mismatched_rate(self):
        self.assertNotIn("2026-11", _pace({**IX, "2026-10": None}, ANNUAL, TODAY))
        self.assertNotIn("2026-11", _pace(IX, {**ANNUAL, "2026-11": 6}, TODAY))

    def test_japan_uses_ex_fresh_food(self):
        def read(path):
            if path.name == "status.json":
                return {"ok": True}
            if path.name == "cpi_core_sa":
                return [[f"2026{m:02d}00", "101" if m == 11 else "100"] for m in range(8,12)]
            return []
        items = {k: {"data": ANNUAL} for k in ("core","cpi")}
        with patch("price_pace._read", read):
            augment({}, ".", "JPN", TODAY, items)
        self.assertEqual(items["core3"]["data"], {"2026-11": 4.0604})
        self.assertNotIn("cpi3", items)

    def test_only_matching_baskets(self):
        g = {"series": {"eu_ix_all":{"EU27_2020":IX}, "core_ix":{"GBR":IX,"CAN":IX},
                        "cpi_ix":{"GBR":IX,"EU27_2020":IX,"IND":IX}}}
        for code, expected in [("GBR", {"core3"}), ("CAN", set()), ("EU", {"cpi3"}), ("IND", set())]:
            items = {"core":{"label":"Core CPIH", "source":"OECD", "data":ANNUAL},
                     "cpi":{"label":"CPI", "source":"Eurostat", "data":ANNUAL}}
            augment(g, ".", code, TODAY, items)
            self.assertEqual(items.keys() - {"cpi", "core"}, expected)

    def test_usa_direct(self):
        items = {"cpi":{}, "cpi3":{"source":"BLS"}}
        augment({}, ".", "USA", TODAY, items)
        self.assertEqual(items["cpi3"], {"source":"BLS"})


if __name__ == "__main__":
    unittest.main()
