"""Offline checks for China Customs monthly USD data and vintage handling."""
from copy import deepcopy
from datetime import date
import json
import unittest
from unittest.mock import patch

import surplus_customs as customs


def table(rows):
    return '<table>' + ''.join(
        '<tr>' + ''.join(f'<td>{v}</td>' for v in row) + '</tr>' for row in rows
    ) + '</table>'


def bulletin(year=2020, month=12, revision=0):
    t = [['Summary of Imports and Exports (In USD) B：Monthly'], ['Unit:US$ million'],
         ['Year&Month', 'Total', 'Export', 'Import', 'Balance', '1to' + str(month)]]
    for i in range(12 + month):
        period = f'{year-1+i//12}.{1+i%12:02}'
        exports = 180_000 + i + revision
        t.append([period, f'{exports+135000:,}', f'{exports:,}', '135,000',
                  f'{exports-135000:,}', 'ignore cumulative columns'])
    return table(t)


def flash():
    # GACC Feb 2026 values, paired with a fixed historical date for offline tests.
    return table([["China's Total Export &amp; Import Values, Feb 2021 (in USD)"],
                  ['Unit: USD 100 Million'], ['Item', '2', '1-to-2', '2', '1-to-2'],
                  ['Total Export &amp; Import', '5,087.8', '10,995.4'],
                  ['Total Export', '2,998.8', '6,565.8'],
                  ['Total Import', '2,089.0', '4,429.6'],
                  ['Export-Import Balance', '909.8', '2,136.2']])


def snapshot():
    rows = {f'{2017+i//12}-{1+i%12:02}': [180.0, 135.0] for i in range(48)}
    return dict(unit='USD billions', rows=rows, through='2020-12', preliminary=None,
                sources={'2018-12': 'archive18', '2019-12': 'archive19',
                         '2020-12': customs.ROOT + 'official.html'}, gdp={})


def index(label='Dec.', early=False):
    title = ('Total Export &amp; Import Values (in USD)' if early else
             'Summary of Imports and Exports (in USD) B: Monthly')
    name = 'flash' if early else 'official'
    return table([[title.replace('USD', 'CNY'), '<a href="bad.html">Dec.</a>'],
                  [title, f'<a href="{name}.html">{label}</a><a href=earlier.html>Jan.</a>']])


class Customs(unittest.TestCase):
    def test_bulletin_millions_and_flash_hundred_millions(self):
        self.assertEqual(customs.parse(bulletin())['2020-12'], [180.023, 135.0])
        self.assertEqual(customs.parse(flash(), True),
                         {'2021-01': [356.70, 234.06], '2021-02': [299.88, 208.90]})

    def test_reject_wrong_units_columns_incomplete_months_and_bad_arithmetic(self):
        for source, old, bad in [
            (bulletin, 'US$ million', 'CNY million'),
            (bulletin, 'Export</td><td>Import', 'Import</td><td>Export'),
            (bulletin, '2019.11', '2019.10'),
            (bulletin, '2019.11', '2019.13'),
            (bulletin, '315,001', '315,010'),
            (flash, 'USD 100 Million', 'USD Million'),
            (flash, '2</td><td>1-to-2', '1-to-2</td><td>2'),
            (flash, 'Feb 2021', 'Mar 2021'),
            (flash, '909.8', '−909.8'),
            (flash, '2,136.2', '1,136.2'),
            (flash, '2,089.0', 'NaN'),
        ]:
            with self.subTest(change=bad), self.assertRaises(ValueError):
                customs.parse(source().replace(old, bad, 1), source is flash)

    def test_no_january_estimate_without_two_named_columns(self):
        row = customs.parse(flash().replace("1-to-2", "other"), True)
        self.assertEqual(list(row), ['2021-02'])
        d = snapshot()
        customs.merge(d, row, 'flash', True)
        with self.assertRaisesRegex(ValueError, 'Gap'):
            customs.validate(d)

    def test_lunar_new_year_then_official_revisions(self):
        out = snapshot()
        f = customs.parse(flash(), True)
        customs.merge(out, f, 'flash', True)
        customs.validate(out)
        self.assertEqual(out['through'], '2020-12')
        self.assertEqual(out['preliminary'], '2021-02')
        self.assertIn('January–February', out['derived']['2021-01'])
        self.assertEqual(out['sources']['2021-01'], 'flash')
        customs.merge(out, customs.parse(bulletin(2021, 1)), 'jan')
        customs.merge(out, f, 'flash', True)
        customs.validate(out)
        self.assertEqual(out['rows']['2021-01'], [180.012, 135.0])
        self.assertNotIn('derived', out)
        self.assertEqual(out['sources']['2021-01'], 'jan')
        self.assertEqual(out['preliminary'], '2021-02')
        customs.merge(out, customs.parse(bulletin(2021, 2, 5)), 'feb')
        official = deepcopy(out)
        customs.merge(out, f, 'flash', True)
        customs.merge(out, customs.parse(bulletin()), 'stale')
        self.assertEqual(customs.validate(out), official)
        self.assertIsNone(out['preliminary'])
        self.assertEqual(out['rows']['2021-02'], [180.018, 135.0])

    def test_update_refreshes_same_url_with_new_values(self):
        d = snapshot()
        original = deepcopy(d)
        pages = {
            customs.BULLETIN: index(), customs.FLASH: index('Feb.', True),
            customs.ROOT + 'official.html': bulletin(revision=7),
            customs.ROOT + 'flash.html': flash(),
            customs.GDP: json.dumps({'values': {'NGDPD': {
                'CHN': {'2019': 14000}, 'WEOWORLD': {'2019': 88000}}}}),
        }
        with patch.object(customs, 'get', side_effect=pages.__getitem__):
            out = customs.update(d)
        self.assertEqual(d, original)
        self.assertEqual(out['rows']['2020-12'], [180.03, 135.0])
        self.assertEqual(out['rows']['2021-01'], [356.7, 234.06])
        self.assertEqual(out['gdp']['2019'], [14_000, 88_000])

    def test_december_revisions_apply_only_to_prior_year(self):
        d = snapshot()
        del d['sources']['2019-12']
        pages = {customs.ROOT + 'monthly2019.html': index(),
                 customs.ROOT + 'official.html': bulletin(2019, 12, 170)}
        with patch.object(customs, 'get', side_effect=pages.__getitem__):
            out = customs.revise_history(d)
        changed = [k for k in d['rows'] if d['rows'][k] != out['rows'][k]]
        self.assertEqual(changed, [f'2018-{i:02}' for i in range(1, 13)])
        self.assertEqual(out['rows']['2018-12'], [180.181, 135])
        self.assertEqual(out['through'], d['through'])
        self.assertEqual(out['sources']['2019-12'], customs.ROOT + 'official.html')
        self.assertNotIn('2019-12', d['sources'])
        pages[customs.ROOT + 'official.html'] = bulletin(2018)
        with patch.object(customs, 'get', side_effect=pages.__getitem__), \
                self.assertRaisesRegex(ValueError, 'Incorrect December'):
            customs.revise_history(d)

    def test_year_rollover_discovery_and_month_mismatch(self):
        pages = {
            customs.BULLETIN: '<table></table>',
            customs.ROOT + 'monthly2020.html': index(),
            customs.ROOT + 'official.html': bulletin(),
        }
        with patch.object(customs, 'date') as clock, \
                patch.object(customs, 'get', side_effect=pages.__getitem__):
            clock.today.return_value = date(2021, 2, 5)
            rows, _ = customs._read_release(customs.BULLETIN, False)
            self.assertEqual(max(rows), '2020-12')
            pages[customs.BULLETIN] = index('Nov.')
            with self.assertRaisesRegex(ValueError, 'Index month'):
                customs._read_release(customs.BULLETIN, False)

    def test_january_does_not_keep_december_flash_as_annual_revision_source(self):
        old = snapshot()
        old.update(through='2020-11', preliminary='2020-12')
        old['sources']['2020-12'] = 'december-flash'
        customs.merge(old, customs.parse(bulletin(2021, 1)), 'january-1B')
        customs.validate(old)
        self.assertNotIn('2020-12', old['sources'])
        self.assertEqual(old['rows']['2020-12'], [180.011, 135.0])
        self.assertIsNone(old['preliminary'])

    def test_reject_unfinished_month_and_inconsistent_release_status(self):
        with patch.object(customs, 'date') as clock:
            clock.today.return_value = date(2020, 12, 15)
            with self.assertRaisesRegex(ValueError, 'unfinished'):
                customs.validate(snapshot())
        for bad in [dict(unit='USD million'), dict(through='2020-11'),
                    dict(through='2021-01'), dict(preliminary='2020-12')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                customs.validate(dict(snapshot(), **bad))

    def test_bad_source_cannot_partially_update_the_history(self):
        old = snapshot()
        original = deepcopy(old)
        with patch.object(customs, 'get', side_effect=OSError), patch('builtins.print'), \
                self.assertRaisesRegex(ValueError, 'Both customs releases'):
            customs.update(old)
        self.assertEqual(original, old)


if __name__ == '__main__':
    unittest.main()
