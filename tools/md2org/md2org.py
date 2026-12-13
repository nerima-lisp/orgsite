import argparse
import copy
import difflib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

from preprocess import CJK_RANGES, EXPLICIT_ID, FENCE, HEADING, inline_code_boundaries, preprocess, slug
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


def render_headings(ast):
    headers = [copy.deepcopy(node) for node in walk(ast['blocks'], 'Header')]
    if not headers:
        return []
    document = {'pandoc-api-version': ast['pandoc-api-version'], 'meta': {}, 'blocks': headers}
    env = dict(os.environ, MD2ORG_CONFIG=json.dumps({'render_headings': True, 'links': {},
                                                     'explicit_ids': {}, 'cjk_ranges': CJK_RANGES}))
    result = pandoc(json.dumps(document), '-f', 'json', '-t', 'org', '--wrap=none',
                    '--lua-filter', str(HERE / 'filter.lua'), env=env)
    rendered = [line[2:] for line in result.splitlines() if line.startswith('* ')]
    if len(rendered) != len(headers):
        raise ValueError('pandoc returned unexpected heading output')
    return rendered


def headings(source, ast, rendered=None):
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
    for position, item in enumerate(walk(ast['blocks'], 'Header')):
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
        result[candidate] = '*' + (rendered[position] if rendered is not None else title)
    if rendered is not None:
        visible = []
        first_h1 = True
        for item, heading in zip(walk(ast['blocks'], 'Header'), rendered):
            if item['c'][0] == 1 and first_h1:
                first_h1 = False
            else:
                visible.append(' '.join(heading.split()).casefold())
        for key, value in result.items():
            if value.startswith('*') and visible.count(' '.join(value[1:].split()).casefold()) > 1:
                result[key] = None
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


def resolve_links(path, ast, parsed, root, findings=None, source=''):
    links = {}
    for item in walk(ast['blocks'], 'Link'):
        target = item['c'][2][0]
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or (parts.path and not parts.path.endswith('.md')):
            continue
        if not parts.path and not parts.fragment:
            continue
        target_path = (path.parent / unquote(parts.path)).resolve() if parts.path else path
        if parts.path and target_path not in parsed and target_path.exists():
            continue
        anchor = parsed.get(target_path, (None, None, None, {}))[3].get(unquote(parts.fragment)) if parts.fragment else ''
        if target_path not in parsed or (parts.fragment and anchor is None):
            if findings is not None:
                line = next((i for i, value in enumerate(source.splitlines(), 1) if target in value), 1)
                findings.append((path.relative_to(root), line, 'unresolved link ' + target))
            continue
        if not parts.path:
            links[target] = anchor
        else:
            links[target] = 'file:' + parts.path[:-3] + '.org' + ('::' + anchor if anchor else '')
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


def map_findings(root, findings, locations):
    mapped = []
    for relative, source_line, syntax in sorted(findings, key=lambda item: (str(item[0]), item[1])):
        found = locations.get((root / relative, source_line))
        if found is None:
            raise ValueError(f'{relative}:{source_line}: cannot locate {syntax} in output')
        mapped.append((relative.with_suffix('.org'), found, syntax, relative, source_line))
    return mapped


def insertion_covers(spans, available):
    # The fingerprint is (side, content, neighbor), so a marker observed on
    # another line does not match this line's expected insertion.
    required = Counter()
    for content, left, right in spans:
        if left is not None:
            required[('L', content, left)] += 1
        if right is not None:
            required[('R', content, right)] += 1
    return Counter(available) == required


def convert(root):
    root = root.resolve()
    files = selected(root)
    parsed = {}
    sources = {}
    prepared_sources = {}
    all_findings = []
    for path in files:
        source = path.read_text(encoding='utf-8')
        sources[path] = source
        prepared, findings, origins = preprocess(source, with_origins=True)
        prepared_sources[path] = (prepared, origins)
        prepared, replacements = protect(prepared)
        try:
            ast = parse(prepared)
        except subprocess.CalledProcessError as error:
            raise ValueError(f'{path.relative_to(root)}: pandoc: {error.stderr}') from error
        try:
            rendered = render_headings(ast)
        except subprocess.CalledProcessError as error:
            raise ValueError(f'{path.relative_to(root)}: pandoc: {error.stderr}') from error
        explicit, anchors = headings(source, ast, rendered)
        parsed[path] = (prepared, ast, explicit, anchors, replacements)
        all_findings.extend((path.relative_to(root), line, kind) for line, kind in findings)
    outputs = {}
    locations = {}
    spaced = {}
    space_marker = os.urandom(8).hex()
    for path, (prepared, ast, explicit, _, replacements) in parsed.items():
        destination = path.with_suffix('.org')
        if destination.exists():
            raise ValueError(f'output already exists: {destination.relative_to(root)}')
        links = resolve_links(path, ast, parsed, root, all_findings, sources[path])
        config = {'explicit_ids': dict.fromkeys(explicit, True), 'links': links, 'cjk_ranges': CJK_RANGES}
        env = dict(os.environ, MD2ORG_CONFIG=json.dumps(config))
        try:
            output = pandoc(prepared, '-f', FORMAT, '-t', 'org', '--wrap=none',
                            '--lua-filter', str(HERE / 'filter.lua'), env=env)
        except subprocess.CalledProcessError as error:
            raise ValueError(f'{path.relative_to(root)}: pandoc: {error.stderr}') from error
        outputs[path] = restore(output, replacements)
        validate_output(path.relative_to(root), outputs[path], sources[path])
        needed = {line for relative, line, _ in all_findings if root / relative == path}
        if needed:
            original_prepared, origins = prepared_sources[path]
            marked, marked_replacements, tokens = protect(original_prepared, origins, needed)
            marked_config = dict(config, space_marker=space_marker)
            marked_env = dict(os.environ, MD2ORG_CONFIG=json.dumps(marked_config))
            try:
                marked_output = pandoc(marked, '-f', FORMAT, '-t', 'org', '--wrap=none',
                                       '--lua-filter', str(HERE / 'filter.lua'), env=marked_env)
            except subprocess.CalledProcessError as error:
                raise ValueError(f'{path.relative_to(root)}: pandoc: {error.stderr}') from error
            marked_output = restore(marked_output, marked_replacements)
            marker_pattern = re.compile(
                'MD2ORGSPACED' + re.escape(space_marker) + '([LR]):([0-9a-f]*):([0-9a-f]*)END')
            unmarked = marked_output
            for token in tokens:
                unmarked = unmarked.replace(token, '')
            unmarked = marker_pattern.sub('', unmarked)
            line_map = {}
            matcher = difflib.SequenceMatcher(a=unmarked.splitlines(), b=outputs[path].splitlines(), autojunk=False)
            for tag, start, end, actual_start, actual_end in matcher.get_opcodes():
                if tag == 'equal' or (tag == 'replace' and end - start == actual_end - actual_start):
                    line_map.update((start + offset + 1, actual_start + offset + 1) for offset in range(end - start))
            positions = []
            for token, source_line in tokens.items():
                position = marked_output.find(token)
                if position >= 0:
                    positions.append((position, position + len(token), source_line))
                    annotated_line = marked_output.count('\n', 0, position) + 1
                    if annotated_line in line_map:
                        locations[(path, source_line)] = line_map[annotated_line]
            positions.sort()
            # Tokens mark the end of each source line; split the marked output
            # by them so a joined paragraph keeps per-line insertions.
            found = {}
            start = 0
            for position, end, source_line in positions:
                found[source_line] = [
                    (side, bytes.fromhex(text).decode('utf-8'), bytes.fromhex(neighbor).decode('utf-8'))
                    for side, text, neighbor in marker_pattern.findall(marked_output[start:position])
                ]
                start = end
            spaced[path] = found
    filtered = []
    for relative, source_line, kind in all_findings:
        if kind == 'inline code needs manual review':
            spans, other = inline_code_boundaries(sources[root / relative].splitlines()[source_line - 1])
            available = spaced.get(root / relative, {}).get(source_line, [])
            if spans and not other and insertion_covers(spans, available):
                continue
        filtered.append((relative, source_line, kind))
    mapped = map_findings(root, filtered, locations)
    for path, output in outputs.items():
        path.with_suffix('.org').write_text(output, encoding='utf-8')
        path.unlink()
    return mapped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    try:
        findings = convert(args.root)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 1
    for path, line, kind, source, source_line in findings:
        print(f'{path}:{line}: {kind} ({source}:{source_line})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
