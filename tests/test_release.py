from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.check_release import check

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def altered(self, change):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'release'
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
            change(copy)
            with self.assertRaises((ValueError, SyntaxError)):
                check(copy)

    def test_exact_inventory(self):
        self.assertEqual(check(ROOT)['files'], 22)
        self.altered(lambda p: (p / 'unintended.txt').write_text('extra'))
        self.altered(lambda p: (p / 'AGENTS.md').unlink())

    def test_disclosure_patterns(self):
        samples = ['AK' + 'IA' + 'A' * 16, 'gh' + 'p_' + 'a' * 32,
                   '/' + 'Users' + '/synthetic/sample',
                   '-----BEGIN ' + 'PRIVATE KEY-----']
        for sample in samples:
            self.altered(lambda p, s=sample: (p / 'README.md').write_text(s))

    def test_links_modes_and_symlinks(self):
        self.altered(lambda p: (p / 'README.md').write_text('[bad](missing.md)'))
        self.altered(lambda p: (p / 'README.md').write_text('[outside](../outside.md)'))
        self.altered(lambda p: (p / 'README.md').chmod(0o755))
        def symlink(p):
            (p / 'README.md').unlink()
            (p / 'README.md').symlink_to('LICENSE')
        self.altered(symlink)

    def test_syntax_and_controls(self):
        self.altered(lambda p: (p / 'replica_shift/report.py').write_text('invalid python ?'))
        self.altered(lambda p: (p / 'README.md').write_text('control\x1b'))


if __name__ == '__main__':
    unittest.main()
