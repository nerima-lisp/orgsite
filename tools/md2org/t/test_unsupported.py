import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class UnsupportedTests(unittest.TestCase):
    def test_unconverted_syntax_is_reported_and_preserved(self):
        samples = [('[TOC]', 'table of contents'), ('<!-- comment -->', 'HTML comment'),
                   ('before <!-- comment --> after', 'HTML comment'),
                   ('$x+y$', 'math'), ('$$x+y$$', 'math'),
                   ('Term\n: Definition', 'definition list'), ('::: custom', 'fenced notation'),
                   ('==marked==', 'mark'), ('^raised^', 'superscript'),
                   ('H~2~O', 'subscript'), ('---\ntitle: Keep\n---', 'front matter')]
        for source, kind in samples:
            with self.subTest(kind=kind, source=source), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'README.md').write_text((source + '\n\n# Title\n') if kind == 'front matter' else ('# Title\n\n' + source + '\n'))
                result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                        env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(kind, result.stdout)
                self.assertIn(source, (root / 'README.org').read_text())
