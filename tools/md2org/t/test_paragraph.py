import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class ParagraphTests(unittest.TestCase):
    def test_consecutive_markers_continue_paragraph(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\nIntro:\n- a\n- b\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (root / 'README.org').read_text()
            self.assertIn('Intro: - a - b', output)
            self.assertNotIn('\n- ', output)

    def test_paragraph_then_list_marker_without_blank(self):
        text = ('# Title\n\nor stores and returns a thunk\'s value, and `kv-increment` adds a delta (default\n'
                '1) to a key\'s numeric value, treating an absent key as 0.\n')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text(text)
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (root / 'README.org').read_text()
            self.assertIn('delta (default 1) to a key', output)
            self.assertNotIn('\n1)', output)
