"""Offline contract checks for the national input collector."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import national as n


def table(rows):
    return '<table>'+''.join('<tr>'+''.join('<td>'+cell+'</td>' for cell in row)+'</tr>' for row in rows)+'</table>'


class NationalTests(unittest.TestCase):
    def test_sidra_price_category_and_pay_concepts(self):
        def rows(code, category='7170'):
            return json.dumps([{'D3C':'Mês (Código)'}]+[
                {'D1C':'1','D2C':code,'D3C':f'2025{m:02}','D4C':category,'V':'4.3','MN':'%'}
                for m in range(1,13)])
        for key, code in [('earn_yy','8826'),('realw_yy','8837'),('food','2265')]:
            with patch.object(n,'get',return_value=rows(code)):
                self.assertEqual(n.sidra(n.BRA_RATES[key])['2025-12'],4.3)
        with patch.object(n,'get',return_value=rows('2265','7169')):
            with self.assertRaisesRegex(ValueError,'Wrong IPCA category'):
                n.sidra(n.BRA_RATES['food'])
        with patch.object(n,'get',return_value=rows('8826')):
            with self.assertRaisesRegex(ValueError,'measure'):
                n.sidra(n.BRA_RATES['realw_yy'])

    def test_nbs_month_vs_annual(self):
        raw = """<title>National Economy in 2024</title>
        In 2024, the total value added of industrial enterprises above the designated size increased by 5.8 percent.
        In December, the total value added of the industrial enterprises above the designated size grew by 6.2 percent year on year.
        In 2024, the investment in fixed assets (excluding rural households) reached 51,437.4 billion yuan, up by 3.2 percent.
        In December, the surveyed unemployment rate in urban areas was 5.1 percent.
        Investment in infrastructure went up by 4.4 percent, manufacturing up by 9.2 percent and real estate development down by 10.6 percent."""
        results=n.parse_nbs(raw,"202501")
        self.assertEqual(results["ip"],{"2024-12":6.2})
        self.assertEqual(results["prop"],{"2024-12":-10.6})

    def test_nbs_february_is_not_a_single_month_growth_release(self):
        raw = """<title>National Economy in the first two months</title>
        In February, the total retail sales of consumer goods grew by 0.35 percent compared with that of the previous month.
        In the first two months, the investment in fixed assets (excluding rural households) declined by 2.3 percent.
        In February, the urban surveyed unemployment rate was 5.4 percent."""
        self.assertNotIn("retail", n.parse_nbs(raw,"202503"))

    def test_nbs_distinguishes_month_and_year_and_producer_food(self):
        header=["","Growth Rate M/M (%)","Growth Rate Y/Y (%)","Year to date"]
        raw="<title>Consumer Price Index in March 2025</title>"+table([
            header,["Consumer Price Index","-0.4","0.7","0.9"],["Services","0.0","1.3","1.1"],
            ["Of which: Food","0.3","-2.1","0.1"],["Of which: Excluding food and energy","-0.1","1.0","0.5"]])
        result=n.parse_nbs(raw,"202504")
        self.assertEqual(result["core"],{"2025-03":1.0})
        self.assertEqual(result["food"],{"2025-03":-2.1})
        raw="<title>Industrial Producer Price Indexes in March 2025</title>"+table([
            header,["I. Producer Price Indexes for Industrial Products","0.3","0.5","0.6"],["Food","0.4","0.8","0.1"]])
        self.assertEqual(n.parse_nbs(raw,"202504"),{"ppi":{"2025-03":0.5}})

    def test_rolling_series_preserves_history_and_revisions(self):
        old={"2024-01":1,"2024-02":2}
        self.assertEqual(n.merge_series("core",old,{"2024-02":2.1,"2024-03":3}),
                         {"2024-01":1,"2024-02":2.1,"2024-03":3})
        for broken in ({"2024-01":1},{"2024-01":1,"2024-03":4},{"2024-13":3},{"2024-03":float("nan")}):
            with self.assertRaises(ValueError): n.merge_series("core",old,broken)

    def test_one_failed_part_preserves_cache_and_verification_date(self):
        old={"series":{"core":{"CHN":{"2024-02":2}}},
             "provenance":{"CHN":{"core":{"verified":"2024-03-01"}}}}
        with patch.object(n,"problems",[]):
            result=n.publish(old,{"core":{"BRA":{"2024-02":1.0}}},{},{})
            self.assertEqual(result["series"]["core"]["CHN"],{"2024-02":2})
            self.assertEqual(result["provenance"]["CHN"]["core"]["status"],"cached")
            self.assertEqual(result["provenance"]["CHN"]["core"]["verified"],"2024-03-01")
            with self.assertRaises(RuntimeError): n.publish(old,{},{},{})

    def test_failed_write_preserves_previous_version(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/"test.json"
            n.write_atomic(path,{"valid":1})
            with self.assertRaises(ValueError): n.write_atomic(path,{"invalid":float("inf")})
            self.assertEqual(path.read_text(),'{"valid":1}')

    def test_annual_core_does_not_fill_missing_month(self):
        changes={f"2024-{k:02d}":.1 for k in range(1,13)}
        self.assertEqual(n.compound12(changes),{"2024-12":1.21})
        del changes["2024-05"]
        changes["2025-01"]=.5
        self.assertFalse(n.compound12(changes))


if __name__ == "__main__":
    unittest.main()
