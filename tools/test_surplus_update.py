"""Offline regression tests for the daily China surplus refresh."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import surplus_update as update


def categories():
    return {'rows': {'2020-03': {'World': [12, 8], 'Group': [12, 8]}},
            'ytd': {'2020-02': {'World': [16, 9]}}}


class HistoryTests(unittest.TestCase):
    def test_sparse_monthly_and_ytd_are_independent(self):
        old = categories()
        new = deepcopy(old)
        new['rows']['2020-06'] = {'World': [1, 2], 'Group': [1, 2]}
        update.validate('partners', old, new)
        del new['rows']['2020-03']
        with self.assertRaises(ValueError):
            update.validate('partners', old, new)

    def test_lost_category_and_bad_values(self):
        old = categories()
        for value in ([None, 3], [2, True], [float('inf'), 1], [-1, 3], [3], [float('nan'), 0]):
            new = deepcopy(old)
            new['rows']['2020-03']['Group'] = value
            with self.assertRaises(ValueError):
                update.validate('partners', old, new)
        del new['rows']['2020-03']['Group']
        with self.assertRaises(ValueError):
            update.validate('partners', old, new)

    def test_gold_annual_and_monthly(self):
        flow = {'exports': 4, 'imports': 50}
        old = {'annual': {'2020': flow}, 'monthly': {'2021-01': flow}}
        update.validate('gold', old, old)
        for field, key in [('annual', '2021'), ('monthly', '2021-02')]:
            with self.assertRaises(ValueError):
                update.validate('gold', old, {**old, field: {key: flow}})
        for key in ('2020-13', '2021-2', '9999-12'):
            new = deepcopy(old)
            new['monthly'][key] = flow
            with self.assertRaises(ValueError):
                update.validate('gold', old, new)

    def test_volume_dates_and_alignment(self):
        old = {'published': '2020-05-20', 'columns': ['month', 'index'],
               'rows': [['2020-02', 100], ['2020-03', 102]], 'as_of': '2020-03',
               'worldExports': [80, 90], 'worldImports': [90, 100]}
        update.validate('volume', old, old)
        for change in [{'rows': [old['rows'][1]]*2}, {'rows': [['2020-01', 100], old['rows'][1]]},
                       {'published': '2020-04-01'}, {'as_of': '2020-04'}, {'worldExports': [80]}]:
            with self.assertRaises(ValueError):
                update.validate('volume', old, {**old, **change})


class RunnerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data = patch.object(update, 'DATA', Path(folder.name))
        data.start()
        self.addCleanup(data.stop)
        self.path = update.DATA / 'partners.json'
        self.raw = json.dumps(categories(), indent=2).encode() + b'\n'
        self.path.write_bytes(self.raw)

    def test_one_timeout_does_not_block_healthy_feed(self):
        other = update.DATA / 'china_products.json'
        other.write_bytes(self.raw)

        def run(args, *, input, timeout, capture_output):
            self.assertEqual(timeout, update.TIMEOUT)
            if args[-1] == 'china_products':
                raise subprocess.TimeoutExpired(args, timeout)
            data = json.loads(input)
            data['rows']['2020-04'] = data['rows']['2020-03']
            return subprocess.CompletedProcess(args, 0, json.dumps(data).encode(), b'')

        log = io.StringIO()
        with patch.object(update, 'FEEDS', {'partners': (), 'china_products': ()}), \
                patch.object(subprocess, 'run', side_effect=run), redirect_stdout(log):
            self.assertEqual(update.main(), {'partners': True, 'china_products': False})
        self.assertIn('::warning title=China surplus (china_products)::Timed out', log.getvalue())
        self.assertIn('2020-04', json.loads(self.path.read_bytes())['rows'])
        self.assertEqual(other.read_bytes(), self.raw)

    def test_checked_only_skips_rewrite(self):
        with patch.object(update, 'collect', return_value=dict(categories(), checked='2020-06-03')):
            self.assertTrue(update.refresh('partners'))
        self.assertEqual(self.path.read_bytes(), self.raw)

    def test_bad_update_retains_bytes_and_interrupted_write_removes_temp(self):
        with patch.object(update, 'collect', return_value=dict(categories(), rows={})), \
                redirect_stdout(io.StringIO()):
            self.assertFalse(update.refresh('partners'))
        with patch.object(Path, 'replace', side_effect=OSError), self.assertRaises(OSError):
            update.replace(self.path, self.raw, {'x': 2})
        self.assertEqual(self.path.read_bytes(), self.raw)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_newer_snapshot_during_fetch_is_preserved(self):
        self.path.write_bytes(b'newer')
        with self.assertRaises(ValueError):
            update.replace(self.path, self.raw, categories())
        self.assertEqual(self.path.read_bytes(), b'newer')


if __name__ == '__main__':
    unittest.main()
