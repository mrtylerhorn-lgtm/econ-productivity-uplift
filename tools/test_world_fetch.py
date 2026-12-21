"""Regression checks for the Canadian monthly measures in world.json. No network."""
import json
import unittest
from datetime import date
from unittest.mock import patch

import world_fetch as w

TODAY = date(2026, 12, 21)


def row(vector, value):
    points = []
    for i in range(180):
        y, m = divmod(2011 * 12 + 11 + i, 12)
        points.append(dict(refPer=f"{y}-{m+1:02d}-01", frequencyCode=6,
                           scalarFactorCode=0, statusCode=0, value=value))
    return dict(status="SUCCESS", object=dict(responseStatusCode=0, productId=18100256,
                                              vectorId=vector, vectorDataPoint=points))


def refresh(world, rows):
    with patch("builtins.print"):
        w.refresh_can_core(world, TODAY, lambda url, timeout: json.dumps(rows))
    return world


class CanadaCore(unittest.TestCase):
    def test_response_order_and_ids(self):
        self.assertIn("vectorIds=108785715,108785714&", w.CAN_QUERY)
        data = refresh({}, [row(108785714, 2.0), row(108785715, 1.7)])
        self.assertEqual(data["can_core"]["trim"]["2026-11"], 1.7)
        self.assertEqual(data["can_core"]["median"]["2026-11"], 2.0)
        self.assertEqual(data["can_core_meta"]["trim"]["vectorId"], 108785715)
        self.assertEqual(data["can_core_meta"]["trim"]["verified"], "2026-12-21")
        self.assertEqual(data["can_core_meta"]["median"]["status"], "ok")

    def test_never_reuse_unverified_common_as_trim(self):
        old = {"can_core":{"trim":{"2026-10":2.5}}}
        refresh(old, [row(108785713, 2.5), row(108785714, 2.0)])
        self.assertNotIn("trim", old["can_core"])
        self.assertEqual(old["can_core_meta"]["trim"]["status"], "missing")
        self.assertIn("can_core.trim", old["problems"][0])

    def test_protect_vintage_while_updating_sibling(self):
        for issue in ("missing", "unit", "null", "gap", "table", "duplicate", "truncated"):
            with self.subTest(issue=issue):
                old = refresh({}, [row(108785715, 1.7), row(108785714, 2.0)])
                old["can_core_meta"]["trim"]["verified"] = "2026-12-18"
                bad = row(108785715, 5.0)
                pts = bad["object"]["vectorDataPoint"]
                rows = [row(108785714, 2.1), bad]
                if issue == "missing":
                    rows.pop()
                elif issue == "unit":
                    pts[0]["scalarFactorCode"] = 3
                elif issue == "null":
                    pts[5]["value"] = None
                elif issue == "gap":
                    pts[5]["refPer"] = "2012-09-01"
                elif issue == "table":
                    bad["object"]["productId"] = 18100004
                elif issue == "duplicate":
                    rows.append(bad)
                else:
                    pts.pop()
                refresh(old, rows)
                self.assertEqual(old["can_core"]["trim"]["2026-11"], 1.7)
                self.assertEqual(old["can_core_meta"]["trim"]["status"], "cached")
                self.assertEqual(old["can_core_meta"]["trim"]["verified"], "2026-12-18")
                self.assertEqual(old["can_core"]["median"]["2026-11"], 2.1)

    def test_full_outage_retains_verified_data(self):
        data = refresh({}, [row(108785714, 2.0), row(108785715, 1.7)])
        def offline(url, timeout):
            raise TimeoutError
        with patch("builtins.print"):
            w.refresh_can_core(data, date(2026, 12, 22), offline)
        self.assertEqual(len(data["problems"]), 2)
        self.assertTrue(all(m["status"] == "cached" and m["verified"] == "2026-12-21"
                            for m in data["can_core_meta"].values()))


if __name__ == "__main__":
    unittest.main()
