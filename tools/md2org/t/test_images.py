import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class ImageTests(unittest.TestCase):
    def test_image_retains_alt_and_title(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n![Diagram alt](diagram.png "Diagram title")\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (root / 'README.org').read_text()
            self.assertIn('diagram.png', output)
            self.assertIn('Diagram alt', output)
            self.assertIn('Diagram title', output)
