import subprocess
import sys
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from preprocess import format_findings, preprocess, slug


class PreprocessTests(unittest.TestCase):
    def test_admonition_fenced_code(self):
        source = '!!! tip "Title"\n\n    Before\n\n    ```lisp\n    (+ 1 2)\n    ```\n\n    After\n\nOutside\n'
        expected = '::: {.md2org-admonition kind="tip" title="Title"}\n\nBefore\n\n```lisp\n(+ 1 2)\n```\n\nAfter\n\n:::\n\nOutside\n'
        self.assertEqual(preprocess(source), (expected, []))

    def test_admonition_ends_at_eof(self):
        self.assertEqual(preprocess('!!! note\n    Body\n')[0],
                         '::: {.md2org-admonition kind="note" title=""}\nBody\n:::\n')

    def test_no_final_newline(self):
        self.assertEqual(preprocess('!!! note\n    Body')[0],
                         '::: {.md2org-admonition kind="note" title=""}\nBody\n:::\n')

    def test_autolink_is_not_html(self):
        self.assertEqual(preprocess('<https://example.org>\n')[1], [])

    def test_fence_content_is_not_scanned(self):
        source = '````text\n++ctrl+c++\n```\n<span>\n````\n'
        self.assertEqual(preprocess(source), (source, []))

    def test_mermaid_inside_admonition_reports_original_line(self):
        source = '!!! note\n    ```mermaid\n    graph TD\n    ```\n'
        converted, findings = preprocess(source)
        self.assertEqual(findings, [(2, 'Mermaid')])
        self.assertIn('```mermaid\ngraph TD\n```\n', converted)

    def test_key_notation(self):
        for key in ('ctrl+c', 'alt+shift+x', 'enter'):
            with self.subTest(key=key):
                self.assertEqual(preprocess(f'Press ++{key}++.\n')[1], [(1, 'keys')])
        self.assertEqual(preprocess('`++ctrl+c++`\n')[1], [])

    def test_manual_fixture_and_lines(self):
        path = TOOL / 't/fixtures/manual.md'
        _, findings = preprocess(path.read_text(encoding='utf-8'))
        self.assertEqual(findings, [(3, 'content tabs'), (6, 'grid cards'),
                                    (10, 'HTML'), (12, 'Mermaid'),
                                    (16, 'HTML'), (18, 'keys'),
                                    (20, 'empty heading slug')])
        self.assertEqual(format_findings('docs/page.md', findings),
                         'docs/page.md:3: content tabs\n'
                         'docs/page.md:6: grid cards\n'
                         'docs/page.md:10: HTML\n'
                         'docs/page.md:12: Mermaid\n'
                         'docs/page.md:16: HTML\n'
                         'docs/page.md:18: keys\n'
                         'docs/page.md:20: empty heading slug\n')

    def test_heading_slug(self):
        for text, expected in [('Geometry / sprite helpers', 'geometry-sprite-helpers'),
                               ('batch --atomic', 'batch-atomic'), ('日本語', ''),
                               ('Café', 'cafe')]:
            with self.subTest(text=text):
                self.assertEqual(slug(text), expected)
        self.assertEqual(preprocess('## 日本語 {#japanese}\n')[1], [])

    def test_cli_separates_output_and_findings(self):
        path = TOOL / 't/fixtures/manual.md'
        result = subprocess.run([sys.executable, str(TOOL / 'preprocess.py'), str(path)],
                                capture_output=True, text=True, check=True)
        converted, findings = preprocess(path.read_text(encoding='utf-8'))
        self.assertEqual(result.stdout, converted)
        self.assertEqual(result.stderr, format_findings(path, findings))


if __name__ == '__main__':
    unittest.main()
