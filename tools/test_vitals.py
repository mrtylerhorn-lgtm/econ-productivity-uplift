"""Offline checks for the published country and comparison data."""
import json
import math
import tempfile
import unittest
from datetime import date
from statistics import median

import vitals as v
import world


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
        overview = {k for fields in self.model['tabs'].values() for k in fields}
        inflation = {k for fields in v.INFLATION_TABS.values() for k in fields.split()}
        self.assertEqual(overview | inflation, set(v.COLUMNS))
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

    def test_newer_central_bank_rate_replaces_lagging_bis_quote(self):
        raw={'countries':{c:self.raw['countries'][c] for c in ('DEU','JPN')},
             'series':{'policy_m':{'XM':{'2026-11':2.5},'JP':{'2026-11':1.25}},
                       'policy_d':{'XM':{'2026-12-15':2.5},'JP':{'2026-12-15':1.25}}}}
        extra={'series':{'EU':{'policy':{'data':{'2026-12-23':2.75},'source':'ECB'}}}}
        ecb=v.country(raw,{},extra,{},self.jp,'DEU',date(2026,12,24))['items']['policy']
        self.assertEqual((ecb['stamp'],ecb['data']['2026-12'],ecb['source']),('2026-12-23',2.75,'ECB / BIS'))
        with tempfile.TemporaryDirectory() as folder:
            data=v.Path(folder)/'data'
            (data/'bojapi').mkdir(parents=True)
            (data.parent/'status.json').write_text(json.dumps(dict(ok=True,run_date_jst='2026-12-23')))
            values=dict(SURVEY_DATES=[20261220,20261221],VALUES=[1.5,1.75])
            (data/'bojapi/basic_loan').write_text(json.dumps(dict(STATUS=200,RESULTSET=[
                dict(SERIES_CODE='MADR1Z@D',FREQUENCY='DAILY',VALUES=values)])))
            quote=v.boj_rate(data)
            self.assertEqual(quote['data'],{'2026-12-20':1.25,'2026-12-21':1.5})
        self.assertIsNone(v.boj_rate(data))

    def test_real_rate_requires_same_month_and_month_end(self):
        for code, row in self.items.items():
            with self.subTest(economy=code):
                if code == 'EU':
                    self.assertNotIn('realrate', row)
                    continue
                policy, cpi = row['policy'], row['cpi']['data']
                expected = {p:round(x-cpi[p],4) for p,x in policy['data'].items()
                            if p in cpi and p < self.today.strftime('%Y-%m')
                            and p != policy.get('stamp','')[:7]}
                self.assertEqual(row['realrate']['data'], expected)
                self.assertEqual(row['realrate']['unit'], 'pp')

        # Even a daily quote from a closed month isn't a month-end observation.
        raw = {'countries':{'IND':self.raw['countries']['IND']},
               'series':{'policy_m':{'IN':{'2026-08':6,'2026-09':5.75}},
                         'policy_d':{'IN':{'2026-11-12':5.5}},
                         'cpi_yy':{'IND':{'2026-09':6,'2026-10':2,'2026-11':3}}}}
        row = v.country(raw, {}, {}, {}, self.jp, 'IND', date(2026,12,21))['items']
        self.assertEqual(row['realrate']['data'], {'2026-09':-.25})
        raw['provenance']={'policy_m.IN':{'verified':'2026-11-05','status':'cached'},
                           'policy_d.IN':{'verified':'2026-12-21','status':'ok'},
                           'cpi_yy.IND':{'verified':'2026-12-21','status':'ok'}}
        row = v.country(raw, {}, {}, {}, self.jp, 'IND', date(2026,12,21))['items']
        self.assertEqual(row['realrate']['status'],'cached')
        self.assertEqual(row['realrate']['verified'],'2026-11-05')
        self.assertEqual(row['policy']['status'],'ok')

    def test_us_price_components(self):
        direct = v.read(v.ROOT/'data/vitals_extra.json')['series']['USA']
        for key in ('food','energy','serv'):
            self.assertEqual(self.items['USA'][key]['data'], v.tidy(direct[key]['data'], self.today))

    def test_canonical_baskets_cannot_flip_when_sources_arrive_at_different_times(self):
        raw = {'countries':{'DEU':self.raw['countries']['DEU']},
               'series':{'cpi_yy':{'DEU':{'2026-11':1}}, 'core':{'DEU':{'2026-11':2}},
                         'eu_yy_all':{'DEU':{'2026-10':3}},'eu_yy_core':{'DEU':{'2026-10':4}}}}
        items = v.country(raw, {}, {}, {}, self.jp, 'DEU', date(2026,12,21))['items']
        self.assertEqual(items['cpi']['data'], {'2026-10':3})
        self.assertEqual(items['core']['data'], {'2026-10':4})
        self.assertEqual(items['core']['source'], 'Eurostat')

    def test_oecd_cannot_fill_the_us_shutdown(self):
        direct=v.read(v.ROOT/'data/vitals_extra.json')
        raw={'countries':{'USA':self.raw['countries']['USA']}, 'series':{
            'cpi_yy':{'USA':{'2025-10':10,'2026-10':10,'2026-12':20}},
            'food':{'USA':{'2025-10':10,'2026-12':20}}}}
        row=v.country(raw, {}, direct, {}, self.jp, 'USA', self.today)['items']
        for k in ('cpi','food'):
            self.assertNotIn('2025-10',row[k]['data'])
            self.assertNotIn('2026-10',row[k]['data'])

    def test_statcan_categories_and_uk_pace(self):
        direct = v.read(v.ROOT/'data/vitals_extra.json')['series']
        for c, keys in [('CAN', ['core3', 'food', 'energy', 'serv']), ('GBR', ['cpi3'])]:
            for k in keys:
                self.assertEqual(self.items[c][k]['data'], v.tidy(direct[c][k]['data'], self.today))
                if k.endswith('3'):
                    self.assertIn('estimate seasonality',self.items[c][k]['note'])

    def test_brazil_uses_ibge_real_wages(self):
        nat = v.read(v.ROOT/'data/national.json')['series']
        for key, feed in [('earn','earn_yy'),('realw','realw_yy'),('food','food')]:
            self.assertEqual(self.items['BRA'][key]['data'], v.tidy(nat[feed]['BRA'],self.today))
        self.assertIn('three months', self.items['BRA']['realw']['note'])

    def test_core_price_baskets(self):
        canada = v.read(v.ROOT/'data/vitals_extra.json')['series']['CAN']['core']['data']
        japan = {p[:4]+'-'+p[4:6]:float(x) for p,x in v.read(self.jp/'estat/cpi_core_yy')
                 if p.endswith('00') and '01' <= p[4:6] <= '12' and x not in ('',None)}
        germany = self.raw['series']['eu_yy_core']['DEU']
        for code, source in [('CAN',canada), ('JPN',japan), ('DEU',germany)]:
            with self.subTest(economy=code):
                self.assertEqual(self.items[code]['core']['data'], v.tidy(source, self.today))

    def test_inflation_summary_uses_complete_months(self):
        summary = world.inflation_summary(self.model)
        self.assertEqual(set(summary['weights']), set(v.TEN))
        for key, aggregate in [('cpi','weighted'),('core','core')]:
            series = {c:self.items[c][key]['data'] for c in v.TEN if key in self.items[c]}
            months = set.intersection(*(set(s) for s in series.values()))
            self.assertTrue(months)
            self.assertEqual(set(summary[aggregate]), months)
            weights = {c:summary['weights'][c] for c in series}
            for p in months:
                expected = sum(weights[c]*s[p] for c,s in series.items())/sum(weights.values())
                self.assertAlmostEqual(summary[aggregate][p], expected, delta=.000051)
            if key == 'core':
                self.assertEqual(summary['coreCount'],len(series))
            else:
                self.assertEqual(summary['median'], {p:round(median(s[p] for s in series.values()),4)
                                                     for p in months})
                self.assertEqual(summary['above'], {p:sum(s[p] > 2 for s in series.values()) for p in months})
                self.assertEqual(summary['rising'], {p:sum(s[p]>s[v.shift(p,-6)] for s in series.values())
                                                     for p in months if v.shift(p,-6) in months})

        # Missing October 2025 U.S. CPI affects two annual rates and later comparisons.
        for p in ('2025-10','2026-10'):
            for key in ('weighted','median','above','core','rising'):
                self.assertNotIn(p,summary[key])
            self.assertNotIn(v.shift(p,6),summary['rising'])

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
            views={}
            for path,title,desc,body,assets in v.pages(self.raw,self.jp,d,self.today):
                self.assertNotIn(path,views)
                self.assertIn('<table>',body)
                self.assertIn('vitals-plot.js?v=',assets)
                model=json.loads(body.split('id="vdata">')[1].split('</script>')[0])
                views[path]=model
                code=model['code']
                inflation=path=='/g20/inflation/'
                self.assertEqual('inflation' in model,inflation)
                self.assertEqual(set(model['countries']),{code} if code else set(v.COUNTRIES))
                tabs=v.INFLATION_TABS if inflation else v.TABS
                self.assertEqual(model['tabs'],{name:keys.split() for name,keys in tabs.items()})
                if not inflation:
                    self.assertEqual(path,'/g20/'+(code.lower()+'/' if code else ''))
            self.assertEqual(set(views),{'/g20/','/g20/inflation/'} |
                             {'/g20/'+code.lower()+'/' for code in v.COUNTRIES})
            self.assertEqual(views['/g20/']['index'], {
                c:{k:s['label'] for k,s in items.items()} for c,items in self.items.items()})
            self.assertTrue(all('index' not in model for path,model in views.items() if path!='/g20/'))
            inflation=views['/g20/inflation/']
            self.assertEqual(inflation['inflation'],world.inflation_summary(self.model))
            keys={k for fields in inflation['tabs'].values() for k in fields}
            for code in v.COUNTRIES:
                with self.subTest(economy=code):
                    profile=views['/g20/'+code.lower()+'/']['countries'][code]['items']
                    overview=views['/g20/']['countries'][code]['items']
                    prices=inflation['countries'][code]['items']
                    self.assertEqual(profile,self.items[code])
                    self.assertEqual(overview,{k:s for k,s in profile.items() if k in v.COLUMNS})
                    self.assertEqual(prices,{k:s for k,s in profile.items() if k in keys})


if __name__=='__main__':
    unittest.main()
