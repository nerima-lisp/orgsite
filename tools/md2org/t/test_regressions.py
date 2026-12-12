import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preprocess import preprocess
from protect import protect
from md2org import headings


class FenceRegression(unittest.TestCase):
    def test_protected_org_special_lines_are_escaped(self):
        source = '```mermaid\n* Heading\n#+begin_src x\n,* old\n,#+old\n,comma\n    * indented\n```\n'
        _, replacements = protect(source)
        block = next(iter(replacements.values()))
        self.assertIn('\n,* Heading\n,#+begin_src x\n,,* old\n,,#+old\n,comma\n    * indented\n', block)

    def test_protection_tokens_do_not_collide_with_input(self):
        source = 'MD2ORGPROTECTED00000000END <span>one</span> <b>two</b>\n'
        protected, replacements = protect(source)
        self.assertNotIn('MD2ORGPROTECTED00000000END', replacements)
        self.assertEqual(len(replacements), 2)
        for token in replacements:
            self.assertNotIn(token, source)
            self.assertIn(token, protected)

    def test_indented_fence_is_not_scanned(self):
        source = '- item\n\n    ```html\n    <div class="grid cards">\n    === "Tab"\n    ## hidden {#sample}\n    ```\n'
        self.assertEqual(preprocess(source), (source, []))
        protected, replacements = protect(source)
        self.assertEqual(protected, source)
        self.assertEqual(replacements, {})
        ast = {'blocks': [{'t': 'Header', 'c': [2, ['sample', [], []], [{'t': 'Str', 'c': 'Sample'}]]}]}
        self.assertEqual(headings(source + '\n## Sample\n', ast), (set(), {'sample': '*Sample'}))
