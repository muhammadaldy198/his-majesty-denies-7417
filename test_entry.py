import os
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def run_once(folder):
    env = dict(os.environ)
    env['MAKEFUN_OUTPUT_DIR'] = folder
    proc = subprocess.run(
        [sys.executable, '-P', '-s', os.path.join(HERE, 'main.py')],
        cwd='/', env=env, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    with open(os.path.join(folder, 'entry.png'), 'rb') as fh:
        return fh.read()


class GateTest(unittest.TestCase):
    def test_png_is_1024_square_within_cap(self):
        with tempfile.TemporaryDirectory() as folder:
            data = run_once(folder)
        self.assertTrue(data.startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertEqual(struct.unpack('>II', data[16:24]), (1024, 1024))
        self.assertLessEqual(len(data), 1048576)

    def test_two_runs_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as one, \
                tempfile.TemporaryDirectory() as two:
            self.assertEqual(run_once(one), run_once(two))

    def test_only_standard_library(self):
        with open(os.path.join(HERE, 'main.py')) as fh:
            source = fh.read()
        for banned in ('PIL', 'numpy', 'cv2', 'requests'):
            self.assertNotIn(banned, source)


if __name__ == '__main__':
    unittest.main()
