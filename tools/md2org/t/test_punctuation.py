import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class PunctuationTests(unittest.TestCase):
    def test_unicode_punctuation_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\nAlpha — beta – gamma… ‘single’ “double”\n')
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Alpha — beta – gamma… ‘single’ “double”', (root / 'README.org').read_text())
