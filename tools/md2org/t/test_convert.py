import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1]
FIXTURES = TOOL / 't/fixtures'


class ConvertTests(unittest.TestCase):
    def test_convert_links_blocks_and_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / 'docs/src'
            docs.mkdir(parents=True)
            for name in ('basic.md', 'other.md'):
                (docs / name).write_text((FIXTURES / name).read_text())
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, '')
            self.assertEqual((docs / 'basic.org').read_text(),
                             '#+TITLE: Sample title\n* A heading\n** Nested heading\n'
                             '[[file:other.org][page]] [[file:other.org::*Some heading][heading]] '
                             '[[file:other.org::#manual-id][custom]]\n\n'
                             '#+begin_tip A tip\nA paragraph.\n\n#+end_tip\n'
                             '#+begin_src lisp\n(+ 1 2)\n#+end_src\n\n'
                             '#+begin_example\nplain\n#+end_example\n')
            self.assertEqual((docs / 'other.org').read_text(),
                             '#+TITLE: Other\n* Some heading\n* Explicit heading\n'
                             ':PROPERTIES:\n:CUSTOM_ID: manual-id\n:END:\n')
            self.assertFalse((docs / 'basic.md').exists())
            self.assertFalse((docs / 'other.md').exists())

    def test_manual_syntax_is_preserved_and_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / "docs/src"
            docs.mkdir(parents=True)
            (docs / "manual.md").write_text((FIXTURES / "manual.md").read_text())
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([sys.executable, str(TOOL / "md2org.py"), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "docs/src/manual.md:3: content tabs\n"
                             "docs/src/manual.md:6: grid cards\n"
                             "docs/src/manual.md:10: HTML\n"
                             "docs/src/manual.md:12: Mermaid\n"
                             "docs/src/manual.md:16: HTML\n"
                             "docs/src/manual.md:18: keys\n"
                             "docs/src/manual.md:20: empty heading slug\n")
            output = (docs / "manual.org").read_text()
            for content in ("=== \"First\"\n    tab content", "<div class=\"grid cards\" markdown>",
                            "```mermaid\ngraph TD\n```", "<span>raw</span>", "++ctrl+c++"):
                self.assertIn(content, output)
            self.assertNotIn("MD2ORGPROTECTED", output)
            self.assertEqual(output.count("#+begin_example"), 3)
            self.assertEqual(output.count("#+end_example"), 3)

    def test_html_contents_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Title\n\n<span>**bold**</span>\n")
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([sys.executable, str(TOOL / "md2org.py"), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("<span>**bold**</span>", (root / "README.org").read_text())
            self.assertEqual(result.stdout, "README.md:3: HTML\n")

    def test_multiline_html_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Title\n\n<div>\n\n**bold**\n\n</div>\n")
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([sys.executable, str(TOOL / "md2org.py"), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("<div>\n\n,**bold**\n\n</div>", (root / "README.org").read_text())

    def test_collision_leaves_sources_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n')
            (root / 'README.org').write_text('existing\n')
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((root / 'README.md').read_text(), '# Title\n')
            self.assertEqual((root / 'README.org').read_text(), 'existing\n')


if __name__ == '__main__':
    unittest.main()
