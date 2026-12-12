import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]
from link_check import unresolved_links


def heading_matches(output, search):
    normalize = lambda value: ' '.join(value.split()).casefold()
    return sum(normalize(line.lstrip('*').strip()) == normalize(search)
               for line in output.splitlines() if line.startswith('* '))


class LinkTests(unittest.TestCase):
    def test_explicit_id_with_spaces(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n## Visible { #id }\n\n[link](#id)\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (root / 'README.org').read_text()
            self.assertIn(':CUSTOM_ID: id', output)
            self.assertIn('[[#id][link]]', output)
            self.assertNotIn('unresolved link', result.stdout)

    def test_link_checker_detects_plain_text_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'b.org').write_text('* =mkOverlay=\n')
            (root / 'a.org').write_text('[[file:b.org::*=mkOverlay=][ok]]\n[[file:b.org::*mkOverlay][wrong]]\n')
            checked, failures = unresolved_links(root)
            self.assertEqual(checked, 2)
            self.assertEqual(len(failures), 1)
            self.assertIn('*mkOverlay', failures[0][2])
            (root / 'b.org').write_text('* =mkOverlay=\n** =mkOverlay=\n')
            self.assertEqual(len(unresolved_links(root)[1]), 2)

    def test_heading_raw_text_and_same_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / 'docs'
            docs.mkdir()
            (docs / 'a.md').write_text('# A\n\n[remote](b.md#mkoverlay)\n')
            (docs / 'b.md').write_text('# B\n\n## `mkOverlay`\n\n[local](#mkoverlay)\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            a, b = (docs / 'a.org').read_text(), (docs / 'b.org').read_text()
            self.assertIn('[[file:b.org::*=mkOverlay=][remote]]', a)
            self.assertIn('[[*=mkOverlay=][local]]', b)
            self.assertEqual(heading_matches(b, '=mkOverlay='), 1)

    def test_duplicate_headings_report_ambiguous_link(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Title\n\n## Same\n\n## Same\n\n[x](#same_1)\n")
            result = subprocess.run([sys.executable, str(TOOL / "md2org.py"), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("unresolved link #same_1", result.stdout)

    def test_unconverted_and_missing_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n[policy](CONTRIBUTING.md) [missing](missing.md#part)\n')
            (root / 'CONTRIBUTING.md').write_text('# Policy\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (root / 'README.org').read_text()
            self.assertIn('CONTRIBUTING.md', output)
            self.assertIn('missing.md#part', output)
            self.assertIn('missing', result.stdout)
