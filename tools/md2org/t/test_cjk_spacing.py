import os
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from preprocess import is_cjk


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag in ('code', 'b', 'i', 'strong', 'em'):
            self.elements.setdefault(tag, []).append('')
            self.current = tag

    def handle_data(self, data):
        if self.current:
            self.elements[self.current][-1] += data

    def handle_endtag(self, tag):
        if tag == self.current:
            self.current = None


class CjkSpacingTests(unittest.TestCase):
    def convert(self, source, files=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text('# Title\n\n' + source + '\n', encoding='utf-8')
            for name, text in (files or {}).items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8')
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            org = (root / 'README.org').read_text(encoding='utf-8')
            rendered = subprocess.run(
                ['sbcl', '--script', str(TOOL / 't/render-org.lisp'), str(root / 'README.org')],
                text=True, capture_output=True, check=True)
            markup = Markup()
            markup.feed(rendered.stdout)
            return org, result.stdout, markup.elements

    def convert_document(self, markdown):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'README.md').write_text(markdown, encoding='utf-8')
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(TOOL / 'md2org.py'), str(root)],
                                    text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            return (root / 'README.org').read_text(encoding='utf-8'), result.stdout

    def assert_no_inline_warning(self, warnings):
        self.assertNotIn('inline code needs manual review', warnings)

    def test_left_adjacent_code_is_spaced(self):
        org, warnings, elements = self.convert('これは`コード` です。')
        self.assertIn('これは =コード= です。', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_right_adjacent_code_is_spaced(self):
        org, warnings, elements = self.convert('これは `コード`です。')
        self.assertIn('これは =コード= です。', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_fullwidth_punctuation_around_code_is_spaced(self):
        org, warnings, elements = self.convert('句読点、`コード`。')
        self.assertIn('句読点、 =コード= 。', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_existing_spaces_are_not_doubled(self):
        org, warnings, elements = self.convert('すでに `コード` です。')
        self.assertIn('すでに =コード= です。', org)
        self.assertNotIn('  =コード=', org)
        self.assertNotIn('=コード=  ', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_bold_and_italic_adjacent_to_cjk_are_spaced(self):
        org, warnings, elements = self.convert('太字**強調**です。斜体*強調*です。')
        self.assertIn('太字 *強調* です。斜体 /強調/ です。', org)
        self.assertEqual(elements.get('b'), ['強調'])
        self.assertEqual(elements.get('i'), ['強調'])

    def test_heading_marker_is_not_changed(self):
        org, warnings, elements = self.convert('## 見出し`コード`です')
        self.assertIn('* 見出し =コード= です', org)
        self.assertNotIn('*  見出し', org)
        self.assertIn('コード', elements.get('code', []))
        self.assert_no_inline_warning(warnings)

    def test_bold_inside_heading_is_not_a_heading_marker(self):
        org, warnings, elements = self.convert('## 見出し**強調**です')
        self.assertIn('* 見出し *強調* です', org)
        self.assertIn('強調', elements.get('b', []))

    def test_fenced_code_content_is_not_changed(self):
        org, warnings, _ = self.convert('```text\n日本`コード`語\n```')
        self.assertIn('#+begin_src text\n日本`コード`語\n#+end_src', org)
        self.assert_no_inline_warning(warnings)

    def test_link_label_is_spaced_and_stays_a_link(self):
        org, warnings, elements = self.convert('[これは`コード`です](docs/guide.md)',
                                               {'docs/guide.md': '# Guide\n'})
        self.assertIn('[[file:docs/guide.org][これは =コード= です]]', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_edge_whitespace_still_warns(self):
        org, warnings, _ = self.convert('これは` コード`です。')
        self.assertIn('inline code needs manual review', warnings)

    def test_ascii_adjacency_is_left_for_manual_review(self):
        org, warnings, _ = self.convert('x`コード`y')
        self.assertIn('x=コード=y', org)
        self.assertIn('inline code needs manual review', warnings)

    def test_bare_url_with_cjk_and_code_keeps_warning(self):
        org, warnings = self.convert_document('詳細は https://example.com/docsを`コード`で見る\n')
        self.assertIn('inline code needs manual review', warnings)

    def test_multiline_code_span_does_not_hide_url_warning(self):
        org, warnings = self.convert_document('あ`x\ny`い\n詳細は https://e.com/aを`x y`で見る\n')
        self.assertIn('inline code needs manual review', warnings)

    def test_link_with_cjk_url_and_code_keeps_warning(self):
        org, warnings = self.convert_document('詳しくは [こちら](https://example.com/docsを`コード`で見る) を見る\n')
        self.assertIn('inline code needs manual review', warnings)

    def test_title_is_not_spaced_and_keeps_warning(self):
        org, warnings = self.convert_document('# 日本`コード`語\n')
        self.assertEqual(org.splitlines()[0], '#+TITLE: 日本コード語')
        self.assertNotIn('日本 コード 語', org)
        self.assertIn('inline code needs manual review', warnings)

    def test_image_description_is_not_spaced_and_keeps_warning(self):
        org, warnings = self.convert_document('![日本`コード`語](a.png)\n')
        self.assertIn('[[file:a.png]] (日本コード語)', org)
        self.assertNotIn('(日本 コード 語)', org)
        self.assertIn('inline code needs manual review', warnings)

    def test_front_matter_title_is_preserved(self):
        org, warnings = self.convert_document('---\ntitle: 日本`コード`語\n---\n\n# Body\n')
        self.assertIn('title: 日本`コード`語', org)
        self.assertNotIn('日本 コード 語', org)
        self.assert_no_inline_warning(warnings)

    def test_fullwidth_space_is_not_a_cjk_boundary(self):
        self.assertFalse(is_cjk('\u3000'))
        org, warnings, elements = self.convert('日本\u3000`コード`\u3000語')
        self.assertIn('日本\u3000=コード=\u3000語', org)
        self.assertNotIn('日本\u3000 =コード=', org)
        self.assertNotIn('=コード= \u3000語', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_surrogate_pair_cjk_is_spaced(self):
        org, warnings, elements = self.convert('𠮷`コード`です')
        self.assertIn('𠮷 =コード= です', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_hangul_syllable_is_spaced(self):
        org, warnings, elements = self.convert('한국어`코드`입니다')
        self.assertIn('한국어 =코드= 입니다', org)
        self.assertEqual(elements.get('code'), ['코드'])
        self.assert_no_inline_warning(warnings)

    def test_hangul_jamo_is_spaced(self):
        org, warnings, elements = self.convert('\u1100`코드`\u1161')
        self.assertIn('\u1100 =코드= \u1161', org)
        self.assertEqual(elements.get('code'), ['코드'])
        self.assert_no_inline_warning(warnings)

    def test_kana_extended_is_spaced(self):
        org, warnings, elements = self.convert('\U0001B000`コード`です')
        self.assertIn('\U0001B000 =コード= です', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_cjk_extension_g_is_spaced(self):
        org, warnings, elements = self.convert('\U00030000`コード`です')
        self.assertIn('\U00030000 =コード= です', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_cjk_ranges_include_new_scripts(self):
        for character in ('\u1100', '\uAC00', '\U0001B000', '\U00030000'):
            self.assertTrue(is_cjk(character))

    def test_multiline_paragraph_with_two_code_spans(self):
        org, warnings, elements = self.convert('これは`コード`です。\nこちらも`コード`です。')
        self.assertIn('これは =コード= です。', org)
        self.assertIn('こちらも =コード= です。', org)
        self.assertEqual(elements.get('code'), ['コード', 'コード'])
        self.assert_no_inline_warning(warnings)

    def test_list_item_start_has_no_extra_space(self):
        org, warnings, elements = self.convert('- `コード`です')
        self.assertIn('- =コード= です', org)
        self.assertNotIn('-  =コード=', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)

    def test_table_cell_start_has_no_extra_space(self):
        org, warnings, elements = self.convert('| `コード`です |\n| --- |')
        self.assertIn('| =コード= です |', org)
        self.assertNotIn('|  =コード=', org)
        self.assertEqual(elements.get('code'), ['コード'])
        self.assert_no_inline_warning(warnings)


if __name__ == '__main__':
    unittest.main()
