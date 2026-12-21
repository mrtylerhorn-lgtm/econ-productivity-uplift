"""Offline CPB World Trade Monitor checks. Each fixture is deterministic."""
import unittest
from unittest.mock import patch

import surplus_volume as cpb


def fixture():
    months = {('F' if i == 0 else f'F{i}'): f'{2000+i//12}m{1+i%12:02}' for i in range(312)}
    rows = [
        {'B': 'Merchandise world trade, fixed base 2021=100'},
        months,
        {'B': 'Volumes, seasonally adjusted', 'D': 'Values 2021, usd bln'},
        {'B': 'Prices / unit values in usd'},
    ]
    for i, code in enumerate(cpb.CODES.values()):
        values = {key:'100.0' for key in months}
        values['F311'] = str([140, 105, 119, 95, 110, 121, 117][i])
        label = 'China' if '_cn_' in code else {
            'tgz':'World trade', 'xgz':'World exports', 'mgz':'World imports'
        }[code[:3]]
        rows.append({'B':label, 'C':code, 'D':'3200' if label=='China' else '21000', **values})
    return rows


def parsed(rows):
    with patch.object(cpb,'worksheet', return_value=rows):
        return cpb.parse(b'')


class CPBTradeVolumes(unittest.TestCase):
    def test_series_codes_not_row_order(self):
        rows = fixture()
        rows[4:] = rows[4:][::-1]
        d = parsed(rows)
        self.assertEqual(d['rows'][-1],['2025-12',140,105,119,95,110])
        self.assertEqual(d['worldExports'][-1],121)
        self.assertEqual(d['worldImports'][-1],117)

    def test_reject_unexpected_measure_and_missing_values(self):
        changes = [
            (0,'B','Merchandise world trade, fixed base 2015=100'),
            (2,'B','Volumes, not adjusted'),
            (3,'B','Prices in euros'),
            (1,'F70','n/a'),
            (4,'B','India'),
            (5,'F311','nan'),
            (6,'F311','125'),
            (7,'F311','0'),
            (8,'F259','140'),
            (9,'D','3100'),
        ]
        for row, key, value in changes:
            with self.subTest(change=(row,key,value)), self.assertRaises(ValueError):
                rows = fixture()
                rows[row][key] = value
                parsed(rows)

    def test_update_rejects_wrong_workbook_month(self):
        page = (b'<meta name="publicationdatetime" content="2026-11-25T11:00:00+00:00"/>'
                b'<a href="/CPB-world-trade-monitor-september-2026.xlsx">Download</a>')
        with patch.object(cpb, 'download', side_effect=[(page,cpb.LATEST),(b'',cpb.LATEST)]), \
             patch.object(cpb, 'worksheet', return_value=fixture()), \
             self.assertRaisesRegex(ValueError, 'publication date mismatch'):
            cpb.fetch()


if __name__ == '__main__':
    unittest.main()
