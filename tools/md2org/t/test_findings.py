import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class FindingTests(unittest.TestCase):
    def test_transformed_lines_have_locations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = '# Title\n\n* item <span>x</span> here\n\n| <b>x</b> | `y` |\n| --- | --- |\n\n> quote with <span>raw</span>\n\n## **日本語**\n'
            (root / 'README.md').write_text(source)
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = (root / 'README.org').read_text().splitlines()
            findings = re.findall(r'README.org:(\d+): (.*?) \(README.md:(\d+)\)', result.stdout)
            self.assertEqual(len(findings), 4, result.stdout)
            for output_line, kind, source_line in findings:
                expected = {'3': '<span>x</span>', '5': '<b>x</b>', '8': '<span>raw</span>', '10': '日本語'}
                self.assertIn(expected[source_line], lines[int(output_line) - 1], kind)
            self.assertNotIn('MD2ORGLOCATION', '\n'.join(lines))

    def test_findings_point_to_converted_line(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\nPreamble\n\nPress ++ctrl+c++.\n')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            match = re.fullmatch(r'README.org:(\d+): keys \(README.md:5\)\n', result.stdout)
            self.assertIsNotNone(match, result.stdout)
            lines = (root / 'README.org').read_text().splitlines()
            self.assertIn('++ctrl+c++', lines[int(match.group(1)) - 1])
