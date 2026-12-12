import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class UnsupportedStructureTests(unittest.TestCase):
    def test_deep_headings_and_unknown_admonitions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n#### Deep\n\n!!! example "Ex"\n\n!!! Note-Kind "Other"\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = (root / 'README.org').read_text().splitlines()
            for finding, expected in [('unsupported heading level', '*** Deep'),
                                      ('unsupported admonition example', '#+begin_example Ex'),
                                      ('unsupported admonition Note-Kind', '#+begin_Note-Kind Other')]:
                line = next(int(entry.split(':')[1]) for entry in result.stdout.splitlines() if finding in entry)
                self.assertEqual(lines[line - 1], expected)
