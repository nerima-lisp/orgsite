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
