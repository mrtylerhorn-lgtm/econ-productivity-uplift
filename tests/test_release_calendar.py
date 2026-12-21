"""Regression checks for the year-end gap and changes to the BEA titles."""
from datetime import date
from pathlib import Path
import json
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import release_calendar as rc
from build import scheduled_releases


HTML = """<tr><td class="date-cell"><p>Thursday, February 04, 2027</p></td>
<td class="time-cell">08:30</td><td class="desc-cell"><strong>Productivity and Costs (P)</strong> for Fourth Quarter 2026</td></tr>"""
ICS = """BEGIN:VEVENT
DTSTART;VALUE=DATE:20261223
SUMMARY:GDP (Third Estimate), Industries, Corporate Profits, State GDP,
  and State Personal Income, 3rd Quarter 2026
END:VEVENT
BEGIN:VEVENT
DTSTART:20261224
SUMMARY:State GDP (Third Estimate)
END:VEVENT"""


class Calendar(unittest.TestCase):
    def test_year_end(self):
        pages={rc.BLS+'2027/home.htm':HTML,rc.BEA:ICS}
        result=rc.collect('2026-12-21',{},pages.__getitem__)
        self.assertEqual([r[0] for r in result['rows']],['2026-12-23','2027-02-04'])
        self.assertIn('GDP by industry',result['rows'][0][1])
        self.assertIn('preliminary',result['rows'][1][1])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'calendar.json'
            path.write_text(json.dumps(result))
            self.assertIn('4 Feb 2027',scheduled_releases(path,date(2026,12,21)))
            self.assertNotIn('23 Dec',scheduled_releases(path,date(2026,12,24)))
            self.assertFalse(scheduled_releases(path,date(2027,1,10)))

    def test_missing_sources(self):
        prev={'rows':[['2026-11-10','Past (BLS)',''],['2027-03-02','Upcoming (BLS)','']]}
        result=rc.collect('2026-12-21',prev,{}.__getitem__)
        self.assertEqual(result['rows'],prev['rows'][1:])
        self.assertTrue(all('not read' in note for note in result['notes']))

    def test_calendar_fallback(self):
        cached="BEGIN:VEVENT\nDTSTART;TZID=US-Eastern:20261228T083000\nSUMMARY:Productivity and Costs\nEND:VEVENT"
        pages={rc.BLS+'news_release/bls.ics':cached}
        result=rc.collect('2026-12-21',{},pages.__getitem__)
        self.assertEqual(result['rows'][0][0],'2026-12-28')
