"""Offline checks for the published country and comparison data."""
import json
import math
import tempfile
import unittest
from datetime import date
from pathlib import Path

import vitals as v


class Monitor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = v.read(v.ROOT / 'data' / 'g20.json')
        cls.jp = v.ROOT / 'jp' / 'data'
        cls.today = date.fromisoformat(max(cls.raw['asOf'],v.read(v.ROOT/'data/national.json')['asOf'],
                                           v.read(v.ROOT/'data/vitals_extra.json')['checked']))
        cls.model = v.payload(cls.raw, cls.jp, today=cls.today)
        cls.items = {c:x['items'] for c,x in cls.model['countries'].items()}

    def test_every_observation(self):
        self.assertEqual(list(self.items), v.TEN + ['EU'])
        self.assertEqual(set(k for fields in self.model['tabs'].values() for k in fields), set(v.COLUMNS))
        for c, row in self.items.items():
            for k, s in row.items():
                with self.subTest(economy=c, key=k):
                    self.assertIn(s['section'], v.SECTIONS)
                    self.assertTrue(s['source'] and s['url'].startswith('https://') and s['note'])
                    self.assertIn(s['unit'], ('%','index','pp','k'))
                    self.assertEqual(list(s['data']), sorted(s['data']))
                    self.assertTrue(all(math.isfinite(x) for x in s['data'].values()))
                    self.assertTrue(all(('-Q' in t)==(s['freq']=='Q') for t in s['data']))

    def test_quarter_compounding(self):
        for c, row in self.items.items():
            for t, q in row['qoq']['data'].items():
                self.assertAlmostEqual(100*((1+q/100)**4-1),row['ann']['data'][t],delta=.001)
            self.assertTrue(set(row['gdp']['data']) & set(row['ann']['data']))

    def test_noncomparable_rates(self):
        self.assertIn('tjlp',self.items['BRA'])
        self.assertNotIn('y10',self.items['BRA'])
        self.assertIn('CPIH',self.items['GBR']['core']['note'])
        self.assertEqual(self.items['USA']['policy']['digits'],3)
        self.assertIn('Euro area',self.items['EU']['debt']['note'])

    def test_daily_rates_cannot_fill_in_for_missing_month_ends(self):
        raw={'countries':{'IND':self.raw['countries']['IND']},
             'series':{'policy_m':{'IN':{'2026-09':6}},
                       'policy_d':{'IN':{'2026-10-19':6,'2026-11-10':6}}}}
        extra={'series':{'IND':{'policy':{'data':{'2026-12-15':5.75}}}}}
        result=v.country(raw,{},extra,{},self.jp,'IND',date(2026,12,21))['items']['policy']
        self.assertEqual(result['stamp'],'2026-12-15')
        self.assertEqual(result['data'],{'2026-09':6,'2026-12':5.75})

    def test_calendar_gaps_and_conversion(self):
        self.assertEqual(v.shift('2026-Q1',-1),'2025-Q4')
        self.assertEqual(v.shift('2026-01',-1),'2025-12')
        self.assertEqual(v.delta({'2025-02':100,'2026-01':120}),{})
        self.assertAlmostEqual(v.delta({'2025-02':100,'2026-02':125},inv=True)['2026-02'],-20)
        self.assertFalse(v.deflate({'2026-Q1':4},{'2026-01':1,'2026-03':3}))
        self.assertAlmostEqual(v.deflate({'2026-03':5},{'2026-03':2})['2026-03'],100*(105/102-1))
        for invalid in [{'2026-01':float('nan')},{'2026-12':0,'2026-Q3':2},{'2027-01':0}]:
            with self.assertRaises(ValueError):
                v.tidy(invalid,date(2026,12,21))

    def test_routes_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            urls=[]
            for path,title,desc,body,assets in v.pages(self.raw,self.jp,d,self.today):
                urls.append(path)
                self.assertIn('<table>',body)
                self.assertIn('vitals-plot.js?v=',assets)
                model=json.loads(body.split('id="vdata">')[1].split('</script>')[0])
                self.assertEqual(len(model['countries']),1 if model['code'] else 11)
                self.assertEqual(path,'/g20/'+(model['code'].lower()+'/' if model['code'] else ''))
            self.assertEqual(len(set(urls)),12)


if __name__=='__main__':
    unittest.main()
