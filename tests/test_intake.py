"""Offline collector tests. Run from repo root with python -m unittest discover -s tests."""
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from tools import fetch, intake


def source_date(period, freq):
    if freq == "Q":
        return f"{period[:4]}-{int(period[-1]) * 3 - 2:02d}-01"
    if freq == "M":
        return period + "-01"
    if freq == "A":
        return period + "-01-01"
    return period


def workbook_fixture(snapshot, today):
    """Generate the published two-sheet layout from the snapshot's rounded rows."""
    import openpyxl
    book = openpyxl.Workbook()
    book.active.title = "readme"
    book.active.append(["Produced on " + today.strftime("%B %d, %Y")])
    q = book.create_sheet("quarterly")
    q.append(["date", "dLP", "dk", "dhours", "dLQ", "alpha", "dtfp", "dutil", "dtfp_util"])
    k = book.create_sheet("Capital-input-details")
    k.append(["date", "dk_info_processing_equip", "dk_software", "wgt_info_processing_equip", "wgt_software"])
    for sheet in (q, k):
        sheet.append(["1947:Q1"])
    for period, lp, cap, labor, util, eff, it in snapshot["tfp"]["components"]:
        date = period.replace("Q", ":Q")
        q.append([date, lp, cap * 2, 0, labor * 2, .5, util + eff, util, eff])
        k.append([date, it * 4, 0, .5, 0])
    return book


def table_metadata(fid):
    schema = intake.metadata(fid)
    if not schema:
        return ""
    return "".join(f"<th>{name}</th><td>{value.replace('[0-9]{4}', '2017')}</td>"
                   for name,value in zip(("Frequency","Units","Seasonal Adjustment"), schema))


class Replay(fetch.Feeds):
    """Exercise real request routing, CSV validation and XLSX parsing without a network."""

    def __init__(self, snapshot, today):
        super().__init__()
        self.api_key = ""
        self.calls = []
        self.samples = {}
        for series in snapshot["series"].values():
            self.samples[series["id"]] = [
                (source_date(p, series["freq"]), "." if value is None else str(value))
                for p, value in intake.series_points(series).items()
            ]
        daily = snapshot["tipsLatestDaily"]
        self.samples["DFII10"] = [(daily["date"], str(daily["value"]))]
        self.book = workbook_fixture(snapshot, today)

    def get(self, url, **kwargs):
        if url == fetch.SFPAGE:
            return b'<a href="/wp-content/uploads/quarterly_tfp.xlsx">download</a>'
        if url.endswith(".xlsx"):
            stream = io.BytesIO()
            self.book.save(stream)
            return stream.getvalue()
        if "/publicAPI/" in url:
            raise TimeoutError()
        if "/data/" in url:
            fid = url.rsplit("/", 1)[-1]
            self.calls.append(fid)
            rows = self.samples[fid]
            return (table_metadata(fid)+f'<th>Series ID</th><td>{fid}</td><th>Date Range</th><td>{rows[0][0]} to {rows[-1][0]}</td>'
                    '<table id="data-table-observations">' +
                    "".join(f"<tr><th>{d}</th><td>{v}</td></tr>" for d, v in rows) + "</table>").encode()
        fid = parse_qs(urlsplit(url).query)["id"][0]
        self.calls.append(fid)
        rows = self.samples[fid]
        return (f"observation_date,{fid}\n" + "".join(f"{d},{v}\n" for d, v in rows)).encode()


class CollectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads((fetch.DATA / "data.json").read_text())
        cls.today = dt.date.fromisoformat(cls.snapshot["asOf"]) + dt.timedelta(days=7)

    def test_round_trip_every_feed_with_new_and_revised_observations(self):
        feeds = Replay(self.snapshot, self.today)
        old = self.snapshot["series"]["ai_use_work"]
        rows = feeds.samples[old["id"]]
        rows[-1] = (rows[-1][0], "43.2")
        last_date = dt.date.fromisoformat(rows[-1][0])
        quarter = intake.qlabel(last_date.year * 4 + (last_date.month - 1) // 3 + 1)
        rows.append((source_date(quarter, "Q"), "44.1"))
        today = max(self.today, intake.period_end("Q", quarter))
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            (folder / "data.json").write_text(json.dumps(self.snapshot))
            with contextlib.redirect_stdout(io.StringIO()):
                fetch.main(folder, feeds, today, include_legacy=True)
            updated = json.loads((folder / "data.json").read_text())
            audit = updated["intake"]["sources"]
            errors = {k: v["error"] for k, v in audit.items() if v["status"] != "ok"}
            self.assertEqual(errors, {})
            self.assertEqual(len(feeds.calls), len(set(feeds.calls)))
            self.assertEqual(set(audit), set(self.snapshot["series"]) | {"tfp", "tipsLatestDaily"})
            for k in updated["series"]:
                if k != "ai_use_work":
                    self.assertEqual(self.snapshot["series"][k]["values"], updated["series"][k]["values"], k)
            self.assertEqual(updated["tfp"]["components"], self.snapshot["tfp"]["components"])
            latest = audit["ai_use_work"]
            self.assertEqual((latest["added"], latest["revised"]), (1, 1))
            self.assertEqual(latest["latestRevision"]["old"], old["values"][-1])
            self.assertEqual(latest["value"], 44.1)
            news = json.loads((folder / "news.json").read_text())
            self.assertIn("St. Louis Fed AI-use survey", news["new"])
            self.assertEqual((folder / "fetch-log.md").read_text().split("## Problems")[-1].strip(), "- None.")
            later = fetch.refresh(updated, feeds, today + dt.timedelta(days=7))
            self.assertEqual(later["intake"]["sources"]["ai_use_work"]["lastChange"], latest["lastChange"])
            self.assertEqual(fetch.report(later, news)[0]["new"], [])

    def test_bootstrap_three_series_from_start_date(self):
        older = copy.deepcopy(self.snapshot)
        for key in fetch.NEW:
            del older["series"][key]
        out = fetch.refresh(older, Replay(self.snapshot, self.today), self.today)
        for key in fetch.NEW:
            self.assertEqual(out["series"][key]["start"], "2003Q4")
            self.assertEqual(out["series"][key]["values"], self.snapshot["series"][key]["values"])

    def test_failures_retain_entire_vintages_and_last_valid_fetch(self):
        feeds = Replay(self.snapshot, self.today)
        feeds.book["Capital-input-details"].delete_rows(90)
        feeds.samples["RPSGENAIUSAGESHAREWORK"].pop(1)
        daily = feeds.samples["RPSGENAIUSAGESHAREEDLWWOR"]
        daily[-1] = (daily[-1][0], "99.9")
        feeds.samples["DFII10"] = [("2008-01-01", "0.51")]
        feeds.samples["HOANBS"][-1] = (feeds.samples["HOANBS"][-1][0], "150")
        before = copy.deepcopy(self.snapshot)
        result = fetch.refresh(before, feeds, self.today, include_legacy=True)
        self.assertEqual(before, self.snapshot)
        for key in ["tfp", "ai_use_work", "ai_daily_work", "tipsLatestDaily", "output_nfb", "hours_nfb"]:
            self.assertEqual(result["intake"]["sources"][key]["status"], "retained")
            source = result if key in result else result["series"]
            old = before if key in before else before["series"]
            self.assertEqual(source[key], old[key])
        self.assertEqual(result["intake"]["sources"]["oph"]["status"], "ok")

    def test_outage_cannot_advance_data_date(self):
        unavailable = fetch.Feeds()
        with patch.object(unavailable, "get", side_effect=TimeoutError()):
            snapshot = fetch.refresh(self.snapshot, unavailable, self.today)
        self.assertEqual(snapshot["asOf"], self.snapshot["asOf"])
        self.assertEqual(snapshot["intake"]["checked"], str(self.today))
        self.assertEqual(snapshot["series"], self.snapshot["series"])
        self.assertTrue(all(r["status"] == "retained" for r in snapshot["intake"]["sources"].values()))

    def test_series_identity_and_truncation(self):
        with self.assertRaises(ValueError):
            intake.csv_rows(b"observation_date,HOANBS\n2000-01-01,23", "OPHNFB")
        with self.assertRaises(ValueError):
            intake.api_rows({"observations": [], "count": 10, "offset": 0}, "OPHNFB")
        feeds = fetch.Feeds()
        feeds.api_key = "mock"
        with patch.object(feeds, "get", side_effect=[TimeoutError(), table_metadata('OPHNFB').encode()+b'<th>Series ID</th><td>OPHNFB</td><th>Date Range</th><td>2000-01-01 to 2000-01-01</td><table id="data-table-observations"><th>2000-01-01</th><td>23</td></table>' ]):
            self.assertEqual(feeds.fred("OPHNFB", self.today), [("2000-01-01", "23")])

    def test_tracker_metadata_and_scale(self):
        for key in fetch.PRIORITY:
            fid = self.snapshot['series'][key]['id']
            self.assertIsNotNone(intake.metadata(fid))
        raw = Replay(self.snapshot, self.today).get("https://fred.stlouisfed.org/data/OPHNFB")
        for bad in (raw.replace(b'Quarterly',b'Monthly'), raw.replace(b'Index 2017=100',b'Percent'),
                    raw.replace(b'Seasonally Adjusted',b'Not Seasonally Adjusted')):
            with self.assertRaisesRegex(ValueError, "changed or missing"):
                intake.table_rows(bad, "OPHNFB", verify_metadata=True)
        survey = self.snapshot['series']['ai_use_work']
        scaled = [(d, str(v/100)) for d,v in intake.series_points(survey).items()]
        with self.assertRaisesRegex(ValueError, "scale changed"):
            intake.validate_series("ai_use_work", survey, scaled, self.today)

    def test_active_scope_and_table(self):
        active = fetch.refresh(self.snapshot, Replay(self.snapshot, self.today), self.today)
        self.assertEqual(set(active["intake"]["sources"]), set(fetch.PRIORITY) | {"tfp"})
        self.assertEqual(active["series"]["unrate"], self.snapshot["series"]["unrate"])
        raw = (b'<th>Series ID</th><td>OPHNFB</td><th>Date Range</th><td>2024-01-01 to 2024-04-01</td>'
               b'<table id="data-table-observations"><th>2024-01-01</th><td>1.01</td></table>')
        with self.assertRaises(ValueError):
            intake.table_rows(raw, "OPHNFB")
        full = raw + b'<div id="extra-rows">#2024-04-01|2.02</div>'
        self.assertEqual(intake.table_rows(full, "OPHNFB")[-1], ("2024-04-01", "2.02"))
        with self.assertRaises(ValueError):
            intake.table_rows(full, "HOANBS")

    def test_published_survey_wave_need_not_wait_for_quarter_end(self):
        today = dt.date(2026, 12, 22)
        survey = {"freq": "X", "values": [40.5], "dates": ["2026-07-01"]}
        rows = [("2026-07-01", "40.5"), ("2026-10-01", "42.1")]
        new = intake.validate_series("ai_use_work", survey, rows, today)
        self.assertEqual(new["dates"][-1], "2026-10-01")
        with self.assertRaisesRegex(ValueError, "future"):
            intake.validate_series("ai_use_work", survey, rows + [("2027-01-01", "43")], today)
        with self.assertRaisesRegex(ValueError, "unfinished"):
            intake.validate_series("oph", {"freq": "Q", "values": [100], "start": "2026Q3"},
                                   [("2026-07-01", "100"), ("2026-10-01", "101")], today)

    def test_invalid_dates_gaps_and_values(self):
        survey = {"freq": "X", "values": [10], "dates": ["2024-01-01"]}
        first = [("2024-01-01", "10")]
        for row in [("2024-01-01", "5"), ("2023-12-01", "4"), ("2024-03-01", "32"), ("2024-04-01", "nan"),
                    ("2024-04-01", "101"), ("2024-04-01", "-1"), ("3000-01-01", "2")]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                intake.validate_series("ai_use_work", survey, first + [row], self.today)
        series = {"freq": "Q", "values": [10], "start": "2024Q1"}
        for rows in [[], [("2024-01-01", "inf")], [("2024-01-01", "0")],
                     first + [("2024-04-02", "10")], first + [("2024-07-01", "11")],
                     first + [("2024-04-01", "1000")]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                intake.validate_series("oph", series, rows, self.today)
        row = intake.status("OPHNFB", "Q", {"2020Q1": 10}, {"2020Q1": 10}, self.today, None, {})
        self.assertTrue(row["stale"])
        self.assertEqual(row["status"], "ok")

    def test_sf_fed_rejects_wrong_vintage_duplicate_and_accounting_failure(self):
        for reason in ("vintage", "duplicate", "identity"):
            book = workbook_fixture(self.snapshot, self.today)
            if reason == "vintage":
                book["readme"]["A1"] = "Produced on June 1, 2004"
            elif reason == "duplicate":
                book["quarterly"]["A6"] = book["quarterly"]["A5"].value
            else:
                book["quarterly"]["B6"] = 30
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                intake.sf_vintage(book, self.snapshot["tfp"], self.today)


if __name__ == "__main__":
    unittest.main()
