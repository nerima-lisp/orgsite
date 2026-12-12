import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from preprocess import EXPLICIT_ID, FENCE, HEADING, format_findings, preprocess, slug
from protect import protect, restore


HERE = Path(__file__).resolve().parent
FORMAT = 'gfm+attributes+fenced_divs'


def pandoc(source, *args, env=None):
    result = subprocess.run(['pandoc', *args], input=source, text=True,
                            capture_output=True, check=True, env=env)
    return result.stdout


def text_of(value):
    if isinstance(value, list):
        return ''.join(text_of(part) for part in value)
    if isinstance(value, dict):
        tag = value.get('t')
        if tag == 'Str':
            return value['c']
        if tag in ('Space', 'SoftBreak', 'LineBreak'):
            return ' '
        if tag == 'Code':
            return value['c'][1]
        return text_of(value.get('c', []))
    return ''


def walk(value, kind):
    if isinstance(value, list):
        for item in value:
            yield from walk(item, kind)
    elif isinstance(value, dict):
        if value.get('t') == kind:
            yield value
        yield from walk(value.get('c', []), kind)


def parse(source):
    return json.loads(pandoc(source, '-f', FORMAT, '-t', 'json'))


def headings(source, ast):
    explicit = set()
    fence = None
    for line in source.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not marker.group(2).strip():
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        match = HEADING.match(line)
        identifier = EXPLICIT_ID.search(match.group(2)) if match else None
        if identifier:
            explicit.add(identifier.group(1))
    reserved = set(explicit)
    result = {}
    for item in walk(ast['blocks'], 'Header'):
        _, attr, content = item['c']
        identifier = attr[0]
        title = text_of(content)
        if identifier in explicit:
            result[identifier] = '#' + identifier
            continue
        base = slug(title)
        candidate = base
        index = 0
        while not candidate or candidate in reserved:
            index += 1
            candidate = base + '_' + str(index)
        reserved.add(candidate)
        result[candidate] = '*' + title
    return explicit, result


def selected(root):
    files = set(root.glob('docs/**/*.md'))
    files.update(root.glob('README.md'))
    files.update(root.glob('packages/*/README.md'))
    if (root / 'DECISIONS.md').is_file() and (root / 'CONFORMANCE.md').is_file():
        names = ('*_STANDARD.md', 'DECISIONS.md', 'GLOSSARY.md', 'CONFORMANCE.md',
                 'MIGRATION_RUNBOOK.md', 'SUPPLY_CHAIN.md', 'DEPENDENCY_POLICY.md')
        for name in names:
            files.update(root.glob(name))
        files.update(root.glob('templates/README.md'))
    return sorted(path for path in files if path.is_file() and not path.is_symlink())


def resolve_links(path, ast, parsed, root):
    links = {}
    for item in walk(ast['blocks'], 'Link'):
        target = item['c'][2][0]
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path.endswith('.md'):
            continue
        target_path = (path.parent / unquote(parts.path)).resolve()
        replacement = 'file:' + parts.path[:-3] + '.org'
        if parts.fragment:
            if target_path not in parsed:
                raise ValueError(f'{path.relative_to(root)}: unknown link target {target}')
            anchor = parsed[target_path][3].get(unquote(parts.fragment))
            if anchor is None:
                raise ValueError(f'{path.relative_to(root)}: unknown anchor {target}')
            replacement += '::' + anchor
        links[target] = replacement
    return links


def validate_output(path, output, source):
    for token in re.findall(r"MD2ORGPROTECTED[0-9]{8}END", output):
        if token not in source:
            raise ValueError(f"{path}: unresolved protection token {token}")
    stack = []
    for number, line in enumerate(output.splitlines(), 1):
        marker = re.match(r"^[ \t]*#\+(begin|end)_([\w-]+)\b", line, re.I)
        if not marker:
            continue
        action, kind = marker.group(1).lower(), marker.group(2).lower()
        if stack and stack[-1] in ("src", "example") and (action, kind) != ("end", stack[-1]):
            continue
        if action == "begin":
            stack.append(kind)
        elif not stack or stack.pop() != kind:
            raise ValueError(f"{path}:{number}: unmatched end_{kind}")
    if stack:
        raise ValueError(f"{path}: unclosed block {stack[-1]}")


def convert(root):
    root = root.resolve()
    files = selected(root)
    parsed = {}
    sources = {}
    all_findings = []
    for path in files:
        source = path.read_text(encoding='utf-8')
        sources[path] = source
        prepared, findings = preprocess(source)
        prepared, replacements = protect(prepared)
        try:
            ast = parse(prepared)
        except subprocess.CalledProcessError as error:
            raise ValueError(f'{path.relative_to(root)}: pandoc: {error.stderr}') from error
        explicit, anchors = headings(source, ast)
        parsed[path] = (prepared, ast, explicit, anchors, replacements)
        all_findings.extend((path.relative_to(root), line, kind) for line, kind in findings)
    outputs = {}
    for path, (prepared, ast, explicit, _, replacements) in parsed.items():
        destination = path.with_suffix('.org')
        if destination.exists():
            raise ValueError(f'output already exists: {destination.relative_to(root)}')
        links = resolve_links(path, ast, parsed, root)
        env = dict(os.environ, MD2ORG_CONFIG=json.dumps({'explicit_ids': dict.fromkeys(explicit, True), 'links': links}))
        try:
            output = pandoc(prepared, '-f', FORMAT, '-t', 'org', '--wrap=none',
                            '--lua-filter', str(HERE / 'filter.lua'), env=env)
        except subprocess.CalledProcessError as error:
            raise ValueError(f'{path.relative_to(root)}: pandoc: {error.stderr}') from error
        outputs[path] = restore(output, replacements)
        validate_output(path.relative_to(root), outputs[path], sources[path])
    for path, output in outputs.items():
        path.with_suffix('.org').write_text(output, encoding='utf-8')
        path.unlink()
    return all_findings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    try:
        findings = convert(args.root)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 1
    for path, line, kind in findings:
        sys.stdout.write(format_findings(path, [(line, kind)]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
