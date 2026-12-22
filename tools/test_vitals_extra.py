"""Offline checks for FRED, ONS, Statistics Canada and RBI supplements."""
import json
import unittest
from datetime import date

import vitals_extra as v

TODAY = date(2026, 12, 21)


def monthly(through="2026-11", step=1):
    month = "2014-01"
    while month <= through:
        yield month + "-01", 100.0
        month = v.shift(month, step)


class VitalsExtraTests(unittest.TestCase):
    def test_calendar_endpoints_only(self):
        values = {"2024-08": 80., "2024-09": 99., "2024-10": 100.,
                  "2025-08": 100., "2025-10": 105., "2025-11": 110.}
        self.assertEqual(v.calculate(values, "annual"), {"2025-08": 25., "2025-10": 5.})
        self.assertEqual(v.calculate(values, "pace"), {"2025-11": 46.41})
        self.assertEqual(v.calculate(values, "difference"), {"2024-09": 19., "2024-10": 1., "2025-11": 5.})

    def test_quarter_label_and_year_over_year(self):
        values = {"2025-07": 100., "2026-04": 104., "2026-07": 102.}
        self.assertEqual(v.calculate(values, "annual", "Q"), {"2026-Q3": 2.})
        with self.assertRaisesRegex(ValueError, "partial"):
            v.validate(monthly("2026-10", 3), "OPHNFB", TODAY)

    def test_no_interpolation_across_shutdown(self):
        rows = [(p, " . " if p == "2025-10-01" else x) for p, x in monthly()]
        cpi = v.validate(rows, "CPILFENS", TODAY)
        self.assertNotIn("2025-10", cpi)
        self.assertNotIn("2026-10", v.calculate(cpi, "annual"))
        self.assertNotIn("2026-01", v.calculate(cpi, "pace"))
        self.assertIn("2026-11", v.calculate(cpi, "annual"))
        with self.assertRaisesRegex(ValueError, "missing observation"):
            v.validate(rows, "PCEPI", TODAY)

    def test_food_and_energy_leave_missing_months_open(self):
        keys = {key:sid for key,sid,*_ in v.US}
        self.assertEqual((keys["food"], keys["energy"]), ("CPIUFDNS", "CPIENGNS"))
        for sid in (keys["food"], keys["energy"]):
            rows = [(p, "." if p == "2025-10-01" else x) for p,x in monthly()]
            out = v.calculate(v.validate(rows, sid, TODAY), "annual")
            self.assertNotIn("2025-10", out)
            self.assertNotIn("2026-10", out)
            self.assertIn("2026-11", out)

    def test_reject_bad_tables(self):
        rows = list(monthly())
        for bad in (rows[:14], rows + [rows[-1]], rows[:5] + rows[6:], rows[:-1]+[("2026-11-01", "NaN")],
                    rows[:-1]+[("2026-11-01", "300")], list(monthly("2026-12"))):
            with self.assertRaises(ValueError):
                v.validate(bad, "CPIAUCNS", TODAY)
        with self.assertRaisesRegex(ValueError, "unit changed"):
            v.fred(b"<th>Frequency</th><td>Monthly</td><th>Units</th><td>Millions of Persons</td>", "PAYEMS", TODAY)

    def test_canada_vector_and_units(self):
        info = {"vectorId": 41691233, "productId": 18100004,
                "vectorDataPoint": [{"refPer": p, "value": x, "frequencyCode": 6, "scalarFactorCode": 0}
                                    for p, x in monthly()]}
        def read():
            return v.canada(json.dumps([{"status": "SUCCESS", "object": info}]), TODAY)
        self.assertEqual(read()["2026-11"], 100.)
        info["vectorId"] = 41690973
        with self.assertRaises(ValueError):
            read()

    def test_category_series_are_distinct_and_checked(self):
        vectors = {k:spec[0] for k,spec in v.CAN_VECTORS.items()}
        self.assertEqual(vectors, {'core':41691233,'serv':41691230,'food':41690974,'energy':41691239})
        def sample(code):
            return json.dumps([{'status':'SUCCESS','object':{'vectorId':code,'productId':18100004,
                'vectorDataPoint':[dict(refPer=p, value=x, frequencyCode=6, scalarFactorCode=0)
                                   for p,x in monthly()]}}])
        for code in vectors.values():
            self.assertEqual(v.canada(sample(code), TODAY, code)['2026-11'],100)
            with self.assertRaisesRegex(ValueError, "wrong Statistics Canada vector"):
                v.canada(sample(code), TODAY, code+1)

    def test_uk_index_and_cpi_are_not_interchangeable_with_cpih(self):
        months = [dict(date=date.fromisoformat(p).strftime("%Y %b").upper(), value=x) for p,x in monthly()]
        meta = dict(cdid='D7BT',datasetId='MM23',unit='Index, base year = 100',
                    title='CPI INDEX 00: ALL ITEMS 2015=100',date=months[-1]['date'])
        def read():
            return v.uk_cpi(json.dumps(dict(description=meta, months=months)), TODAY)
        self.assertEqual(read()['2026-11'],100)
        meta['title']='CPIH INDEX 00: ALL ITEMS 2015=100'
        with self.assertRaisesRegex(ValueError,'unexpected UK inflation'):
            read()

    def test_ons_keeps_midpoint(self):
        meta = {"cdid": "MGSX", "datasetId": "LMS", "unit": "%", "monthLabelStyle": "three month average",
                "date": "2026 SEP"}
        records = [{"date": date.fromisoformat(p).strftime("%Y %b").upper(), "value": "4.7"}
                   for p, _ in monthly("2026-09")]
        def read():
            return v.ons(json.dumps({"description": meta, "months": records}), TODAY)
        self.assertEqual(max(read()), "2026-09")
        records.pop()
        with self.assertRaises(ValueError):
            read()

    def test_rbi_requires_recent_unambiguous_homepage(self):
        body = (b"<th>Fixed Reverse Repo Rate</th><td>:3.35%</td>"
                b"<th>Policy Repo Rate</th><td> : 6.00% </td> (As at 1.00pm of December 18, 2026)")
        self.assertEqual(v.india(body, TODAY), {"2026-12-21": 6.})
        for bad in (body+body, body.replace(b"2026", b"2023"), body.replace(b"6.00%", b"nan")):
            with self.assertRaises(ValueError):
                v.india(bad, TODAY)

    def test_ecb_keeps_recent_rates_in_force(self):
        def page(rows, unit="Percent"):
            head = {"Series ID": "ECBDFR", "Frequency": "Daily, 7-Day", "Units": unit,
                    "Date Range": rows[0][0]+" to "+rows[-1][0]}
            cells = lambda items: "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in items)
            return (f"<table>{cells(head.items())}</table>"
                    f'<table id="data-table-observations">{cells(rows)}</table>').encode()
        rows = [("2026-06-01", "2.00"), ("2026-12-19", "2.50"), ("2026-12-20", "2.75"), ("2026-12-23", "3.00")]
        self.assertEqual(v.ecb(page(rows), TODAY), {"2026-12-19": 2.5, "2026-12-20": 2.75})
        for bad in (page(rows, "Index"), page(rows[:1]), page([("2026-12-20", "nan")])):
            with self.assertRaises(ValueError):
                v.ecb(bad, TODAY)

    def test_truncated_vintage_cannot_replace_newer_data(self):
        def truncated(url):
            if not url.startswith(v.CAN_DATA.format(vector=41691233)):
                raise TimeoutError("offline")
            points = [{"refPer": p, "value": x, "frequencyCode": 6, "scalarFactorCode": 0}
                      for p, x in monthly("2026-10")]
            return json.dumps([{"status": "SUCCESS", "object": {"vectorId": 41691233,
                                "productId": 18100004, "vectorDataPoint": points}}]).encode()
        old = {"data": {"2026-11": 1.9243}, "latest": "2026-11", "verified": "2026-12-18", "status": "ok"}
        result = v.collect({"series": {"CAN": {"core": old}}}, TODAY, truncated)
        cached = result["series"]["CAN"]["core"]
        self.assertEqual(cached["status"], "cached")
        self.assertEqual(cached["verified"], old["verified"])
        self.assertIn("CAN.core lost observations", result["problems"])

    def test_fallback_preserves_original_status(self):
        def offline(url):
            raise TimeoutError("unavailable")
        old = {"data": {"2026-09": 12.}, "latest": "2026-09", "verified": "2026-10-11", "status": "ok"}
        result = v.collect({"series": {"USA": {"payrolls": old}}}, TODAY, offline)
        cached = result["series"]["USA"]["payrolls"]
        self.assertEqual(cached["verified"], old["verified"])
        self.assertEqual(cached["status"], "cached")
        self.assertEqual(cached["data"], old["data"])
        self.assertEqual(old["status"], "ok")
        self.assertEqual(len(result["problems"]), len({s[1] for s in v.US}) + len(v.CAN_VECTORS) + 4)


if __name__ == "__main__":
    unittest.main()
