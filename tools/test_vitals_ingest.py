"""Offline tests for the international collector. Run from the tools directory."""
import json
import math
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import g20_fetch as fetch
from vitals_ingest import Snapshot, atomic_write, collect, read_rows, validate, freshness

TODAY = date(2026, 12, 21)
Q = {"2025-Q4": 1.2, "2026-Q1": 1.3, "2026-Q2": 1.4, "2026-Q3": 1.5}


def previous():
    return {
        "series": {"gdp": {"yy": {"USA": dict(Q), "JPN": dict(Q)}}},
        "provenance": {"gdp.yy.JPN": {"verified": "2026-12-18"}},
    }


class IntakeTests(unittest.TestCase):
    def test_revisions_accepted_without_erasing_unreturned_or_truncated_series(self):
        for changes in ({}, {"JPN": {"2026-Q3": 1.1}}, {"JPN": dict(list(Q.items())[:-1])}):
            build = Snapshot(previous(), TODAY)
            revised = {**Q, "2026-Q2": -1}
            build.accept("gdp", {"yy": {"USA": revised, **changes}})
            data = build.finish({})
            self.assertEqual(data["series"]["gdp"]["yy"], {"USA": revised, "JPN": Q})
            self.assertEqual(data["provenance"]["gdp.yy.USA"]["verified"], str(TODAY))
            self.assertEqual(data["provenance"]["gdp.yy.JPN"]["verified"], "2026-12-18")
            self.assertEqual(data["provenance"]["gdp.yy.JPN"]["status"], "cached")
            self.assertTrue(data["problems"])

    def test_complete_failure_does_not_make_old_data_look_fresh(self):
        with self.assertRaises(ValueError):
            Snapshot(previous(), TODAY).finish({})

    def test_method_change_cannot_silently_replace_history(self):
        old = {"method": "N", "freq": "Q", "data": Q}
        with self.assertRaises(ValueError):
            validate("cpi_yy", dict(old, method="HICP"), old, TODAY)

    def test_calendar_frequency_range_and_missing_values(self):
        for p, value in [("2027-Q1", 1), ("2025-Q9", 1), ("2025-09", 1), ("2026-Q2", math.nan)]:
            with self.assertRaises(ValueError):
                validate("gdp.yy", {**Q, p: value}, Q, TODAY)
        with self.assertRaises(ValueError):
            validate("emp_rate", {**Q, "2026-Q2": 101}, Q, TODAY)
        self.assertTrue(freshness("policy_d", "2026-10-19", TODAY))
        self.assertFalse(freshness("gov_debt", "2026-Q2", TODAY))

    def test_industry_activity_filter_prevents_mixing_construction_and_manufacturing(self):
        rows = [{"FREQ": "M", "MEASURE": "PRVM", "REF_AREA": "USA", "TIME_PERIOD": "2026-10",
                 "UNIT_MEASURE": "GR", "TRANSFORMATION": "GY", "ACTIVITY": a, "ADJUSTMENT": "Y",
                 "OBS_VALUE": v} for a, v in [("BTE", 1.6), ("C", 1.2), ("F", -1.1)]]
        rows += [dict(rows[0], TIME_PERIOD=p, OBS_VALUE=v, UNIT_MEASURE="IX", TRANSFORMATION="_Z")
                 for p, v in (("2025-10", 100), ("2026-10", 101.6), ("2026-11", 50))]
        with patch.object(fetch, "get_csv", return_value=rows):
            results = fetch.kei()
        self.assertEqual(results["ip_yy"]["USA"], {"2026-10": 1.6})
        self.assertEqual(results["mfg_yy"]["USA"], {"2026-10": 1.2})
        with self.assertRaises(ValueError):
            collect(rows, "REF_AREA", {"FREQ": "M"}, {"USA"})

    def test_bis_nan_is_only_ignored_with_missing_flag(self):
        row = {"REF_AREA": "US", "OBS_VALUE": "NaN", "TIME_PERIOD": "2026-11", "OBS_STATUS": "M"}
        self.assertEqual(collect([row], "REF_AREA", {}, {"US"}), {})
        row["OBS_STATUS"] = "A"
        with self.assertRaises(ValueError):
            collect([row], "REF_AREA", {}, {"US"})

    def test_gov_debt_rejects_inconsistent_valuation(self):
        row = {"FREQ": "Q", "TC_BORROWERS": "G", "TC_LENDERS": "A", "BORROWERS_CTY": "US",
               "UNIT_TYPE": "770", "TC_ADJUST": "A", "UNIT_MEASURE": "367", "UNIT_MULT": "0",
               "COLLECTION": "E", "TIME_PERIOD": "2026-Q2"}
        with patch.object(fetch, "get_csv", return_value=[dict(row, VALUATION="M", OBS_VALUE=109.1),
                                                          dict(row, VALUATION="N", OBS_VALUE=115.4)]):
            self.assertEqual(fetch.bis_tc("G", "N"), {"US": {"2026-Q2": 115.4}})

    def test_stale_series_preserves_actual_observation_period(self):
        data = Snapshot(previous(), TODAY)
        data.accept("gdp", {"yy": {"USA": Q, "JPN": Q}})
        data.accept("earn_yy", {"JPN": {d.replace("2026", "2022"): v for d, v in Q.items()}})
        info = data.finish({})["provenance"]["earn_yy.JPN"]
        self.assertTrue(info["stale"])
        self.assertEqual(info["verified"], str(TODAY))

    def test_bad_csv_and_wrong_dataflow_fail_closed(self):
        api = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA,/all"
        for raw in (b"<html>error</html>", b"DATAFLOW,FREQ,TIME_PERIOD,OBS_VALUE\nwrong,Q,2026-Q2,123"):
            with self.assertRaises(ValueError):
                read_rows(raw, api)

    def test_invalid_write_leaves_the_existing_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "vitals.json"
            atomic_write(target, {"a": 3})
            with self.assertRaises(ValueError):
                atomic_write(target, {"a": float("inf")})
            self.assertEqual(json.loads(target.read_text()), {"a": 3})


if __name__ == "__main__":
    unittest.main()
