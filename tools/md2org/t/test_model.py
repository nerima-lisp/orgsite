import sys
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from md2org import headings, resolve_links, selected, text_of, walk


def header(level, identifier, text):
    return {'t': 'Header', 'c': [level, [identifier, [], []], [{'t': 'Str', 'c': text}]]}


class ModelTests(unittest.TestCase):
    def test_heading_reserves_title_and_explicit_ids(self):
        source = '# Repeat\n## Repeat\n## Explicit {#repeat_2}\n## Repeat\n'
        ast = {'blocks': [header(1, 'repeat', 'Repeat'), header(2, 'repeat-1', 'Repeat'),
                          header(2, 'repeat_2', 'Explicit'), header(2, 'repeat-2', 'Repeat')]}
        explicit, anchors = headings(source, ast)
        self.assertEqual(explicit, {'repeat_2'})
        self.assertEqual(anchors, {'repeat': '*Repeat', 'repeat_1': '*Repeat',
                                   'repeat_2': '#repeat_2', 'repeat_3': '*Repeat'})

    def test_fenced_header_is_not_an_explicit_id(self):
        source = "# Title\n```markdown\n## Sample {#sample}\n```\n## Sample\n"
        ast = {'blocks': [header(1, 'title', 'Title'), header(2, 'sample', 'Sample')]}
        self.assertEqual(headings(source, ast), (set(), {'title': '*Title', 'sample': '*Sample'}))

    def test_link_resolution_and_missing_anchor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source, target = root / "from.md", root / "to.md"
            def link(address):
                return {"t": "Link", "c": [["", [], []], [], [address, ""]]}
            ast = {"blocks": [link("to.md"), link("to.md#section"),
                              link("to.md#custom"), link("https://example.org/a.md")]}
            parsed = {target: (None, None, None, {"section": "*Section", "custom": "#custom"})}
            self.assertEqual(resolve_links(source, ast, parsed, root),
                             {"to.md": "file:to.org", "to.md#section": "file:to.org::*Section",
                              "to.md#custom": "file:to.org::#custom"})
            findings = []
            result = resolve_links(source, {"blocks": [link("to.md#missing")]}, parsed, root,
                                   findings, "[x](to.md#missing)")
            self.assertEqual(result, {})
            self.assertEqual(findings, [(Path("from.md"), 1, "unresolved link to.md#missing")])

    def test_walker_and_inline_text(self):
        content = [{'t': 'Str', 'c': 'A'}, {'t': 'Space'},
                   {'t': 'Code', 'c': [['', [], []], 'value']},
                   {'t': 'Emph', 'c': [{'t': 'Str', 'c': '!'}]}]
        self.assertEqual(text_of(content), 'A value!')
        nested = [{'t': 'BlockQuote', 'c': [header(2, 'child', 'Child')]}]
        self.assertEqual(list(walk(nested, 'Header')), [nested[0]['c'][0]])

    def test_policy_repository_in_named_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'workspace-name'
            (root / 'templates').mkdir(parents=True)
            for name in ('DECISIONS.md', 'CONFORMANCE.md', 'DOCS_STANDARD.md', 'templates/README.md'):
                (root / name).write_text('text')
            self.assertEqual({str(p.relative_to(root)) for p in selected(root)},
                             {'DECISIONS.md', 'CONFORMANCE.md', 'DOCS_STANDARD.md', 'templates/README.md'})

    def test_d12_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            files = ['README.md', 'docs/src/index.md', 'docs/notes/a.md',
                     'packages/one/README.md', 'AGENTS.md', 'CHANGELOG.md',
                     't/fixture.md', '.github/ISSUE_TEMPLATE/bug.md',
                     'skills/example/SKILL.md']
            for name in files:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('text')
            self.assertEqual({str(p.relative_to(root)) for p in selected(root)},
                             {'README.md', 'docs/src/index.md', 'docs/notes/a.md',
                              'packages/one/README.md'})


if __name__ == '__main__':
    unittest.main()
