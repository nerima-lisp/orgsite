import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class OrgEmphasisTests(unittest.TestCase):
    def test_org_emphasis_is_reported_and_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n5 * 3 * 2 and /u/ and =a= and +1+ and _x_\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Org emphasis', result.stdout)
            output = (root / 'README.org').read_text()
            self.assertIn('/u/ and =a= and +1+', output)

    def test_url_and_code_are_not_reported(self):
        sys.path.insert(0, str(TOOL))
        from preprocess import preprocess
        _, findings = preprocess('`/u/` [link](https://example.test/a/b) /proc/<pid>/fd packages/<crate>/tests/\n')
        self.assertFalse(any(kind == 'Org emphasis' for _, kind in findings))
