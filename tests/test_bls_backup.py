"""Offline BLS fallback tests."""
import datetime as dt
import json
import unittest
from unittest.mock import Mock

from tools import bls_backup


def response(code, periods):
    rows = [{"year": year, "period": period, "value": str(value)} for year, period, value in periods]
    return json.dumps({"status": "REQUEST_SUCCEEDED",
                       "Results": {"series": [{"seriesID": code, "data": rows}]}}).encode()


class BackupTests(unittest.TestCase):
    today = dt.date(2026, 12, 21)
    quarterly = dict(id="OPHNFB", freq="Q", start="2025Q1", values=[110, 111, 112, 113, 114, 115])
    sample = [("2026", "Q03", 116), ("2026", "Q02", 115.2), ("2026", "Q01", 114),
              ("2025", "Q04", 113), ("2025", "Q03", 112)]

    def test_quarterly_revision_and_append(self):
        get = Mock(return_value=response("PRS85006093", self.sample))
        updated = bls_backup.update("oph", self.quarterly, self.today, get)
        get.assert_called_once_with(bls_backup.URL + "PRS85006093", attempts=1, timeout=15)
        self.assertEqual(updated["values"], [110, 111, 112, 113, 114, 115.2, 116])
        self.assertEqual(self.quarterly["values"][-1], 115)
        self.assertEqual(updated["fetched"], str(self.today))

    def test_monthly_across_years(self):
        old = dict(id="CES2000000016", freq="M", start="2025-09", values=[95, 96, 97, 98, 99])
        rows = [("2026", "M02", 100), ("2026", "M01", 99), ("2025", "M13", 92),
                ("2025", "M12", 98), ("2025", "M11", 97), ("2025", "M10", 96)]
        get = Mock(return_value=response(old["id"], rows))
        updated = bls_backup.update("hrs_construction", old, self.today, get)
        self.assertEqual(updated["values"], [95, 96, 97, 98, 99, 100])

    def test_reject_invalid_responses(self):
        s = self.sample
        for body in [b'{"status":"REQUEST_FAILED"}', response("PRS85006103", s),
                     response("PRS85006093", []), response("PRS85006093", s + s),
                     response("PRS85006093", s + [("2026", "Q04", 117)]),
                     response("PRS85006093", s + [("2026", "M03", 118)]),
                     response("PRS85006093", s[2:] + [("2025", "Q02", 111)]),
                     response("PRS85006093", s[:3] + s[4:] + [("2025", "Q02", 111)]),
                     response("PRS85006093", s + [("2025", "Q02", "NaN")]),
                     response("PRS85006093", s + [("2025", "Q02", 70)])]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                bls_backup.update("oph", self.quarterly, self.today, Mock(return_value=body))

    def test_allowlist(self):
        self.assertEqual(len(bls_backup.IDS), 11)
        self.assertFalse(bls_backup.supports("RPSGENAITSA"))
        self.assertTrue(bls_backup.supports("CES4142000016"))
        self.assertEqual(bls_backup.IDS["COMPRNFB"], "PRS85006153")


if __name__ == "__main__":
    unittest.main()
