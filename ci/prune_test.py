import contextlib
import io
import json
import os
import unittest
from unittest import mock

import prune


def v(text):
    return {tuple(map(int, s.split('.'))) for s in text.split()}


class RetentionTest(unittest.TestCase):
    def test_policy(self):
        for name, versions, keep in (
            ('empty', '', ''),
            ('single', '1.0.0', '1.0.0'),
            ('newest minor keeps five', '1.0.0 1.0.1 1.0.2 1.0.3 1.0.4 1.0.5 1.0.6',
             '1.0.2 1.0.3 1.0.4 1.0.5 1.0.6'),
            ('older minors keep one', '1.0.0 1.0.3 1.1.0 1.1.1 1.2.0', '1.0.3 1.1.1 1.2.0'),
            ('older majors keep one', '0.9.0 1.0.4 1.1.0 1.1.7 2.0.0 2.0.1 2.1.0',
             '0.9.0 1.1.7 2.0.1 2.1.0'),
            ('numeric order', '1.9.9 1.10.2 1.10.10 9.0.0 10.0.0', '1.10.10 9.0.0 10.0.0'),
            ('gaps', '3.2.1 3.2.9 3.7.0 3.7.4', '3.2.9 3.7.0 3.7.4'),
        ):
            with self.subTest(name):
                self.assertEqual(prune.retained(v(versions)), v(keep))

    def run_main(self, rows, incomplete=(), dry_run=False):
        deleted = []

        def api(url, *args, optional=False):
            if 'DELETE' in args:
                deleted.append(int(url.rsplit('/', 1)[1]))
                return b''
            if '/package_files' in url:
                done = int(url.split('/package_files')[0].rsplit('/', 1)[1]) not in incomplete
                return json.dumps([{'file_name': 'install.json' if done else 'a.zip'}]).encode()
            page = int(url.rsplit('=', 1)[1])
            return json.dumps(rows[(page - 1) * 100:page * 100]).encode()

        env = {'PLUGIN': 'p', 'CI_API_V4_URL': 'https://gitlab.invalid/api/v4', 'CI_PROJECT_ID': '1'}
        with mock.patch.dict(os.environ, env), mock.patch.object(prune, 'api', api), \
                contextlib.redirect_stdout(io.StringIO()):
            prune.main(dry_run)
        return deleted

    @staticmethod
    def row(number, version, **extra):
        return {'id': number, 'name': 'p', 'version': version, 'package_type': 'generic',
                'status': 'default', **extra}

    def test_only_matching_stable_packages(self):
        rows = [self.row(1, '1.0.0'), self.row(2, '1.0.1'), self.row(3, '1.1.0'),
                self.row(4, '0.0.0-nightly.3.0123abcd'), self.row(5, '1.0.0-rc.1'),
                self.row(6, '0.1.0', name='other'), self.row(7, '1.0.0', package_type='npm')]
        self.assertEqual(self.run_main(rows), [1])
        self.assertEqual(self.run_main(rows, dry_run=True), [])

    def test_incomplete_package_does_not_displace_good_one(self):
        rows = [self.row(1, '1.0.0'), self.row(2, '1.0.1'), self.row(3, '1.1.0')]
        self.assertEqual(self.run_main(rows, incomplete={2}), [])

    def test_pagination(self):
        rows = [self.row(i, f'1.0.{i}') for i in range(150)]
        self.assertEqual(sorted(self.run_main(rows)), list(range(145)))


if __name__ == '__main__':
    unittest.main()
