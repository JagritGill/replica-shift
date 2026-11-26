import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(*arguments):
    return subprocess.run([sys.executable, '-B', '-m', 'replica_shift', *map(str, arguments)],
                          cwd=ROOT, capture_output=True, text=True, timeout=10)


class CLITests(unittest.TestCase):
    def invalid(self, path, *arguments):
        result = run(path, *arguments)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertNotIn('Traceback', result.stderr)

    def test_json_and_inclusive_gates(self):
        path = ROOT / 'examples/add-node.json'
        result = run(path, '--json', '--max-hidden-slots', 4, '--max-added-copy-slots', 6)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['totals']['hidden_membership_slots'], 4)
        for arguments in [('--max-hidden-slots', 3), ('--max-added-copy-slots', 5)]:
            result = run(path, '--json', *arguments)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)['schema_version'], 1)

    def test_invalid_json_and_encoding(self):
        bad = [b'null', b'{}', b'{"size":1,"size":2}', b'NaN', b'Infinity', b'\xff',
               b'\xef\xbb\xbf{}', b'1' * 5000, b'[' * 1500 + b']' * 1500,
               b'{"size":1,}', b'{"size":true}']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.json'
            for data in bad:
                path.write_bytes(data)
                self.invalid(path)

    def test_file_byte_boundary(self):
        data = b'{"size":1,"replicas":1,"before":[],"after":[]}'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.json'
            path.write_bytes(data + b' ' * (65536 - len(data)))
            self.assertEqual(run(path).returncode, 0)
            path.write_bytes(path.read_bytes() + b' ')
            self.invalid(path)

    def test_regular_file_requirement(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            self.invalid(base / 'missing')
            self.invalid(base)
            link = base / 'link'
            link.symlink_to(ROOT / 'examples/add-node.json')
            self.invalid(link)
            fifo = base / 'fifo'
            os.mkfifo(fifo)
            self.invalid(fifo)

    def test_invalid_arguments_and_determinism(self):
        path = ROOT / 'examples/add-node.json'
        for value in ['-1', '1.5', 'NaN', '١', str((1 << 70) + 1), '1' * 5000]:
            self.invalid(path, '--max-hidden-slots', value)
        self.invalid(path, '--unknown')
        self.assertEqual(run(path).stdout, run(path).stdout)


if __name__ == '__main__':
    unittest.main()
