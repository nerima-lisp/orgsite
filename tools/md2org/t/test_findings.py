import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class FindingTests(unittest.TestCase):
    def test_findings_point_to_converted_line(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\nPreamble\n\nPress ++ctrl+c++.\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            match = re.fullmatch(r'README.org:(\d+): keys \(README.md:5\)\n', result.stdout)
            self.assertIsNotNone(match, result.stdout)
            lines = (root / 'README.org').read_text().splitlines()
            self.assertIn('++ctrl+c++', lines[int(match.group(1)) - 1])
