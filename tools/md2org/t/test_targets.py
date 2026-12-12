import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class TargetTests(unittest.TestCase):
    def test_target_and_radio_text_survives(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\nBefore <<target>> and <<<radio>>> after.\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (root / 'README.org').read_text()
            self.assertIn('<<target>>', output)
            self.assertIn('<<<radio>>>', output)
            self.assertIn('Org target', result.stdout)
