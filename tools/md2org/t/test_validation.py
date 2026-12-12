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
                def fake_pandoc(source, *args, **kwargs):
                    if 'json' in args:
                        return ast
                    return invalid if '# B' in source else '#+TITLE: A\n'
                with patch.object(md2org, 'pandoc', side_effect=fake_pandoc):
                    with self.assertRaisesRegex(ValueError, 'b.md'):
                        md2org.convert(root)
                self.assertTrue((docs / 'a.md').exists())
                self.assertTrue((docs / 'b.md').exists())
                self.assertFalse((docs / 'a.org').exists())
                self.assertFalse((docs / 'b.org').exists())

    def test_unmatched_end_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unmatched end_note'):
            md2org.validate_output('a.md', '#+end_note\n', '')

    def test_nested_markers_in_literal_blocks_are_ignored(self):
        for kind in ('src', 'example'):
            with self.subTest(kind=kind):
                md2org.validate_output('a.md', f'#+begin_{kind}\n#+begin_note\n#+end_note\n#+end_{kind}\n', '')

    def test_pandoc_failure_identifies_file_and_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# A\n')
            failure = subprocess.CalledProcessError(2, ['pandoc'], stderr='specific error')
            with patch.object(md2org, 'pandoc', side_effect=failure):
                with self.assertRaisesRegex(ValueError, 'README.md.*specific error'):
                    md2org.convert(root)
            self.assertTrue((root / 'README.md').exists())
