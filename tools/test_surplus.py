"""Economic identities and time alignment used by the published dashboard."""
import json
import unittest
from copy import deepcopy
import surplus
import surplus_customs as customs


class TradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=surplus.build()

    def test_calendar_year_ends(self):
        rows=self.d['annual']
        self.assertEqual([int(t[0]) for t in rows], list(range(1992,int(rows[-1][0])+1)))
        raw=surplus.read('surplus_customs')['structural']
        for y,m,b,total,china,world in rows:
            self.assertTrue(0<china<world)
            r=raw[y]
            self.assertAlmostEqual(b-m,surplus.net(r['9'])+surplus.net(r['68']))
            self.assertAlmostEqual(total,surplus.net(r['TOTAL']))

    def test_reject_mixed_annual_returns(self):
        def row(k,t):
            return dict(reporterCode=156,freqCode='A',period='2015',partnerCode=0,partner2Code=0,
                        motCode=0,customsCode='C00',classificationSearchCode='S4',flowCode=t,
                        cmdCode=k,primaryValue=100e9 if k=='TOTAL' else 10e9)
        rows=[row(k,t) for k in [*'56789','68','TOTAL'] for t in 'XM']
        response=lambda:json.dumps(dict(count=len(rows),data=rows))
        self.assertEqual(customs.annual_values(response(),2015)['TOTAL'],[100,100])
        rows[2]['partnerCode']=842
        with self.assertRaises(ValueError):customs.annual_values(response(),2015)
        rows.pop(2)
        with self.assertRaises(ValueError):customs.annual_values(response(),2015)

    def test_adjustments_and_sections(self):
        for field in ('rows','ytd'):
            for k,periods in self.d['products'][field].items():
                for row in periods:
                    self.assertTrue(set('0123456789') | {'28','32','33','34','67','68','75','76','77','78'} <= set(row))
                    for j in (0,1):
                        self.assertGreaterEqual(row['7'][j]+.00001,sum(row[z][j] for z in ('75','76','77','78')))
                        if 'chips' in row:self.assertLessEqual(row['chips'][j],row['77'][j])
                        if 'gold' in row:self.assertLessEqual(row['gold'][j],row['9'][j]+.05)
                # Signed bridge counts the remainder of section 9 once, and metals once.
                diff=lambda key:surplus.net(periods[0][key])-surplus.net(periods[1][key])
                self.assertAlmostEqual(diff('total'),diff('manufactures')+diff('68')+
                                       sum(diff(c) for c in '012349'),delta=.00002)

    def test_gold_gap(self):
        g=deepcopy(surplus.read('gold'))
        del g['monthly']['2025-04']
        self.assertEqual(surplus.gold_pair(g,'2025-10',True),(None,None))
        self.assertIsNotNone(surplus.gold_pair(g,'2025-10',False)[0])

    def test_partner_history(self):
        rows=self.d['geography']
        self.assertEqual([int(t[0]) for t in rows],list(range(2018,int(rows[-1][0])+1)))
        data=surplus.read('partners')
        for y,us,rest in rows:
            self.assertAlmostEqual(us+rest,surplus.net(data['ytd'][y+'-12']['World']))

    def test_constant_price_contribution(self):
        for exports,imports,global_growth,share,contribution in self.d['shocks']:
            self.assertAlmostEqual(contribution,share*exports/global_growth,places=5)
            self.assertGreater(global_growth,2)
            self.assertLess(share,100)

    def test_current_account_comparison(self):
        trade={k:x-m for k,x,m in self.d['ttm']}
        for q,custom,goods,services,income,transfers,ca,*_ in self.d['account']:
            self.assertAlmostEqual(custom,trade[f"{q[:4]}-{int(q[-1])*3:02d}"],places=3)
            self.assertAlmostEqual(ca,goods+services+income+transfers,delta=.5)


if __name__=='__main__':
    unittest.main()

