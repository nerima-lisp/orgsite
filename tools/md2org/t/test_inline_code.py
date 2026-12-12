import os
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class Codes(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == 'code':
            self.current = ''

    def handle_data(self, data):
        if self.current is not None:
            self.current += data

    def handle_endtag(self, tag):
        if tag == 'code' and self.current is not None:
            self.values.append(self.current)
            self.current = None


class InlineCodeTests(unittest.TestCase):
    def convert(self, source):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n' + source + '\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            self.assertEqual(result.returncode, 0, result.stderr)
            rendered = subprocess.run(['sbcl', '--script', str(TOOL / 't/render-org.lisp'), str(root / 'README.org')],
                                      text=True, capture_output=True, check=True)
            parser = Codes()
            parser.feed(rendered.stdout)
            return parser.values, result.stdout

    def test_equals_in_inline_code_round_trips(self):
        codes, warnings = self.convert('`docs != null`')
        self.assertEqual(codes, ['docs != null'])
        self.assertEqual(warnings, '')

    def test_title_keeps_inline_code_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Docs `a=b`\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / 'README.org').read_text(), '#+TITLE: Docs a=b\n')

    def test_adjacent_slash_is_reported_if_code_does_not_round_trip(self):
        for source, expected in [('`.so`/`.dylib`', ['.so', '.dylib']), ('`.o`/`.so`', ['.o', '.so']), ('pre`foo`', ['foo'])]:
            with self.subTest(source=source):
                codes, warnings = self.convert(source)
                self.assertTrue(codes == expected or 'inline code' in warnings, (codes, warnings))
