import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class OrgSyntaxTests(unittest.TestCase):
    def test_unintended_org_syntax_is_reported_and_preserved(self):
        examples = ('[[not link]]', '@@html:x@@', '{{{macro(1)}}}', '~/a~')
        for value in examples:
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'README.md').write_text('# Title\n\nText ' + value + ' end.\n')
                result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                        env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Org syntax', result.stdout)
                self.assertIn(value, (root / 'README.org').read_text())
