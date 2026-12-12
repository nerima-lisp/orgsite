import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]


class AdmonitionTests(unittest.TestCase):
    def convert(self, source):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text(source)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return (root / 'README.org').read_text(), result.stdout

    def test_nested_with_fenced_code(self):
        source = '# Title\n\n!!! note "Outer"\n    Before\n\n    !!! tip "Inner"\n        ```lisp\n        (+ 1 2)\n        ```\n\n    After\n'
        output, findings = self.convert(source)
        for fragment in ('#+begin_note Outer', '#+begin_tip Inner', '#+begin_src lisp',
                         '(+ 1 2)', '#+end_src', '#+end_tip', '#+end_note'):
            self.assertIn(fragment, output)
        self.assertLess(output.index('#+begin_note'), output.index('#+begin_tip'))
        self.assertLess(output.index('#+end_tip'), output.index('#+end_note'))
        self.assertEqual(findings, '')

    def test_collapsible_and_tab_indentation(self):
        for marker in ('???', '???+'):
            with self.subTest(marker=marker):
                output, findings = self.convert('# Title\n\n' + marker + ' tip "Folded"\n\tBody\n')
                self.assertIn('#+begin_tip Folded', output)
                self.assertIn('Body', output)
                self.assertIn('#+end_tip', output)
                self.assertEqual(findings, '')

    def test_inline_options_and_quoted_title(self):
        output, findings = self.convert('# Title\n\n!!! note inline end "A \\"quoted\\" title"\n    Body\n')
        self.assertIn('#+begin_note A "quoted" title', output)
        self.assertIn('#+end_note', output)
        self.assertEqual(findings, '')

    def test_unknown_admonition_options_are_preserved_and_reported(self):
        output, findings = self.convert("# Title\n\n!!! note unsupported \\\"Title\\\"\n    Body\n\nAfter\n")
        self.assertIn("#+begin_example", output)
        self.assertIn("!!! note unsupported", output)
        self.assertIn("Body", output)
        self.assertIn("#+end_example", output)
        self.assertIn("admonition", findings)

    def test_titles_with_other_syntax_are_not_protected(self):
        for title in ('Costs $5 to $10', 'See [[x]] and ~a~', '==marked== ^x^'):
            with self.subTest(title=title):
                output, findings = self.convert('# Title\n\n!!! note "' + title + '"\n    Body\n')
                self.assertIn('#+begin_note ' + title, output)
                self.assertIn('#+end_note', output)
                self.assertNotIn(':::', output)
                self.assertEqual(findings, '')

    def test_admonition_in_list(self):
        output, findings = self.convert('# Title\n\n- item\n\n    !!! note "Nested"\n        Body\n')
        self.assertIn('#+begin_note Nested', output)
        self.assertIn('#+end_note', output)
        self.assertEqual(findings, '')
