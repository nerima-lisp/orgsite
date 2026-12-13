import os
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from preprocess import preprocess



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

    def test_inline_code_boundaries(self):
        cases = []
        cases.extend(('`x`' + char + 'z', True) for char in 's/]—')
        cases.extend(('`x`' + char + 'z', False) for char in '.,:!?;\'\")}[- ' + chr(92))
        cases.extend((char + '`x` z', True) for char in '[*p')
        cases.extend((char + '`x` z', False) for char in '-(\'"{ ')
        cases.extend((source, True) for source in ('`a=~b` z', '` x` z', '`x ` z', '`  x  ` z'))
        for source, expected in cases:
            with self.subTest(source=source):
                _, findings = preprocess(source + '\n')
                self.assertEqual(any(kind == 'inline code needs manual review' for _, kind in findings), expected)

    def test_link_label_boundaries_are_not_reported(self):
        cases = (("# [`example`](guide.md)", True),
                 ("[`example`](guide.md)\n======================", True),
                 ("First [`example`](guide.md)\ncontinued\n======", True),
                 ("## [`example`](guide.md)", False),
                 ("[`example`](guide.md)", False),
                 ("[`a]]b`](a.md)", True),
                 ("![`x`](a.png)", True),
                 ("\\[`x`](a.md)", True),
                 ("[`x`](a b.md)", True),
                 ("[`x`](a.md \'x\' z)", True),
                 ("[`x`](<a.md)", True),
                 ("[`x`]()", True),
                 ("[`x`](a.md >)", True),
                 ("[`x`](a.md, b)", True),
                 ("[`a=~b`](guide.md)", True),
                 ("[`example`]", True),
                 ("[`example`](guide.md) and `x`tail", True))
        for source, expected in cases:
            with self.subTest(source=source):
                _, findings = preprocess(source + "\n")
                self.assertEqual(any(kind == "inline code needs manual review"
                                     for _, kind in findings), expected)

    def test_multiline_code_reports_ambiguous_boundaries(self):
        cases = (("word `x\n- y`:x`tail\n", True),
                 ("word `x\n* y`:x`tail\n", True),
                 ("word `x\n+ y`:x`tail\n", True),
                 ("word `x\n1. y`:x`tail\n", True),
                 ("word `x\n1) y`:x`tail\n", True),
                 ("word `x\n  - y`:x`tail\n", True),
                 ("word `x\n> y`:x`tail\n", True),
                 ("word `x\n## y`:x`tail\n", True),
                 ("## Title `x\nword `:y`tail\n", True),
                 ("- item `x\n- next `:y`tail\n", True),
                 ("| a `b |\nword `.c`tail\n", True),
                 ("    echo `date\nword `:x`tail here\n", True),
                 ("given `:set-fn\nnil` or `:unset-fn nil` here\n", True),
                 ("given `:set-fn\nnil` or `x`tail\n", True),
                 ("given `closed` already\n`x`tail\n", True),
                 ("escaped \\`open\ntext` or `x`tail\n", True),
                 ("given `:set-fn\nnil`tail and `other`\n", True))
        for source, expected in cases:
            with self.subTest(source=source):
                _, findings = preprocess(source)
                self.assertEqual(any(kind == "inline code needs manual review"
                                     for _, kind in findings), expected)

    def test_word_adjacent_inline_code_warns_without_rewriting(self):
        for source, expected in (("`format`ted", "=format=ted"),
                                 ("pre`format`", "pre=format=")):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "README.md").write_text("# Title\n\n" + source + "\n")
                result = subprocess.run([sys.executable, str(TOOL / "md2org.py"), str(root)],
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("inline code needs manual review (README.md:3)", result.stdout)
                self.assertIn(expected, (root / "README.org").read_text())

    def test_code_with_both_delimiters_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n`a=~b`\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('inline code needs manual review', result.stdout)
            self.assertIn('=a=~b=', (root / 'README.org').read_text())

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
