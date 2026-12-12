import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class ClassificationTests(unittest.TestCase):
    def test_inline_code_followed_by_colon_is_not_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\nPrevious text.\n`mkApp`: this is prose.\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('definition list', result.stdout)
            self.assertNotIn('#+begin_example', (root / 'README.org').read_text())

    def test_gfm_strikethrough_does_not_split_table(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n| Column |\n| --- |\n| ~~gone~~ |\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('Org syntax', result.stdout)
            output = (root / 'README.org').read_text()
            self.assertNotIn('#+begin_example', output)
            self.assertIn('+gone+', output)
