"""Offline integrity checks for GACC partner releases."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import china_partners as partners


def release():
    def row(cells):
        return '<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr>'

    def flows(key, amount):
        return row([key, 3*amount, 30*amount, 2*amount, 20*amount, amount, 10*amount, '-', '-', '-'])

    data = [row(['(2) Imports and Exports by Country (Region) of Origin/Destination,10.2026']),
            row(['Unit:US$1,000']), row(['Country', 'Total', 'Exports', 'Imports', 'Change']),
            row(['10', '1to10'] * 3 + ['Total', 'Exports', 'Imports']), flows('TOTAL', 100),
            flows('EU', 27), flows('Timor-Leste', 5), flows('ASEAN', 15)]
    for group, members in partners.GROUPS.items():
        if group == 'World':
            continue
        for key in members:
            if key == 'China':
                data.append(row([key, 1, 10, '-', '-', 1, 10, '-', '-', '-']))
            else:
                data.append(flows(key, 1))
    return ''.join(data + [row(['other territory'])] * 200)


class TestPartners(unittest.TestCase):
    def test_constant_membership_and_remainder(self):
        month, ytd = partners.parse(release(), '2026-10')
        self.assertEqual(month['EU-27'], [0.000054, 0.000027])
        self.assertEqual(month['ASEAN-10'], [0.00002, 0.00001])
        self.assertEqual(ytd['China (reimports)'], [0.0, 0.00001])
        for field in (month, ytd):
            for i in (0, 1):
                self.assertAlmostEqual(sum(pair[i] for key, pair in field.items() if key != 'World'),
                                       field['World'][i])

    def test_reject_wrong_period_unit_layout_and_unbalanced_flows(self):
        for old, new in [('10.2026', '10.2025'), ('US$1,000', 'RMB10,000'),
                         ('1to10', '1to9'), ('>300<', '>310<')]:
            with self.subTest(change=old), self.assertRaises(ValueError):
                partners.parse(release().replace(old, new), '2026-10')

    def test_no_imputation_for_overflowing_ytd(self):
        monthly, cumulative = partners.parse(release().replace('>1000<', '>#####<'), '2026-10')
        self.assertIsNone(cumulative)
        self.assertEqual(monthly['World'], [0.0002, 0.0001])

    def test_world_recovery_requires_every_region_and_reconciled_exports(self):
        fields = {key: ["", "", "375", "", "250", "", "125"] for key in
                  ("asia", "africa", "europe", "latinamerica", "northamerica",
                   "oceania", "antarctica", "countriesterritoriesunknown")}
        fields["total"] = ["", "", "####", "", "2,000", "", "####"]
        self.assertTrue(partners.recover_world_imports(fields))
        self.assertEqual(fields["total"][6], "1000")
        fields["asia"][4] = "10"
        self.assertFalse(partners.recover_world_imports(fields))
        del fields["asia"]
        self.assertFalse(partners.recover_world_imports(fields))

    def test_new_year_index_falls_back_to_archive(self):
        current = ('<option value="2027">2027</option>'
                   '<tr><td>Origin/Destination</td><td><span>Jan.</span></td></tr>')
        url = "http://english.customs.gov.cn/Statics/00000000-aaaa-aaaa-aaaa-000000000000.html"
        archive = (f'<tr><td>Origin/Destination</td><td><span>Jan.</span>'
                   f'<a href={url}> Oct.</a></td></tr>')
        with patch.object(partners, 'fetch', side_effect=[current, archive, release(), '']):
            result = partners.refresh()
        self.assertEqual(result['urls']['2026-10'], url)
        self.assertEqual(result['rows']['2026-10']['World'], [0.0002, 0.0001])

    def test_aggregate_asian_imports_rejects_missing_or_invalid_members(self):
        fields = {
            'asia': ['', '', '', '', '10', '', '####'],
            'china': ['', '', '8', '', '-', '', '8'],
            'japan': ['', '', '13', '', '10', '', '3'],
            'africa': [],
        }
        self.assertEqual(partners.asia_imports(fields, 2), 11)
        with self.assertRaises(ValueError):
            partners.asia_imports(fields, 3)
        fields['japan'][6] = '6'
        with self.assertRaises(ValueError):
            partners.asia_imports(fields, 2)

    def test_derived_period_uses_one_vintage(self):
        data = partners.snapshot()
        partners.ingest(data, '2026-10', 'test', release())
        partners.fill_comparison(data)
        self.assertEqual(data['derivedYtd'], {'2026-09': '2026-10'})
        self.assertEqual(data['ytd']['2026-09']['World'], [0.0018, 0.0009])
        self.assertNotIn('2026-09', data['rows'])
        self.assertNotIn('2026-08', data['ytd'])
        with patch.object(partners, 'fetch', return_value='<html>site busy</html>'):
            self.assertEqual(partners.refresh(data), data)

    def test_snapshot(self):
        path = Path(partners.__file__).with_name('partners.json')
        if not path.exists():
            path = path.parent.parent / 'data' / 'partners.json'
        d = json.loads(path.read_text())
        self.assertEqual(d['ytd']['2025-10']['World'], [3084.707174, 2119.88846])
        self.assertEqual(d['ytd']['2026-10']['World'], [3782.76108, 2740.167462])
        for year in range(2018, 2026):
            period = f'{year}-12'
            self.assertIn('United States', d['ytd'][period])
            self.assertNotIn(period, d['derivedYtd'])
        # Confirm the country-table reconstruction against 2022-12 table 1B
        # (world flows in USD millions, rounded independently by the publisher).
        self.assertEqual([round(v * 1000) for v in d['ytd']['2022-12']['World']],
                         [3593601, 2715999])
        self.assertEqual(d['ytd']['2022-12']['United States'], [581.782793, 177.644351])
        for field in ['rows', 'ytd']:
            for period, groups in d[field].items():
                self.assertEqual(set(groups), set(partners.GROUPS) | {'Other'})
                self.assertIn(period, d['urls'])
                for i in (0, 1):
                    value = sum(v[i] for key, v in groups.items() if key != 'World')
                    self.assertAlmostEqual(value, groups['World'][i], places=6)


if __name__ == '__main__':
    unittest.main()
