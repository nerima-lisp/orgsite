import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import md2org


class OutputValidationTests(unittest.TestCase):
    def test_invalid_second_file_writes_nothing(self):
        for invalid in ('#+begin_note\nunfinished\n', 'MD2ORGPROTECTED00000000END'):
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                docs = root / 'docs'
                docs.mkdir()
                (docs / 'a.md').write_text('# A\n')
                (docs / 'b.md').write_text('# B\n')
                ast = json.dumps({'blocks': []})
                with patch.object(md2org, 'pandoc', side_effect=[ast, ast, '#+TITLE: A\n', invalid]):
                    with self.assertRaisesRegex(ValueError, 'b.md'):
                        md2org.convert(root)
                self.assertTrue((docs / 'a.md').exists())
                self.assertTrue((docs / 'b.md').exists())
                self.assertFalse((docs / 'a.org').exists())
                self.assertFalse((docs / 'b.org').exists())

    def test_pandoc_failure_identifies_file_and_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# A\n')
            failure = subprocess.CalledProcessError(2, ['pandoc'], stderr='specific error')
            with patch.object(md2org, 'pandoc', side_effect=failure):
                with self.assertRaisesRegex(ValueError, 'README.md.*specific error'):
                    md2org.convert(root)
            self.assertTrue((root / 'README.md').exists())
