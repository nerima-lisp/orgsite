import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote


LINK = re.compile(r'\[\[([^\]\n]+)\](?:\[[^\]\n]*\])?\]')
HEADLINE = re.compile(r'^\*+\s+(.*)$')
COOKIE = re.compile(r'\[(?:\d+%|\d+/\d*)\]')
BLOCK = re.compile(r'^\s*#\+(begin|end)_(src|example)\b', re.I)


def key(text):
    return ' '.join(COOKIE.sub(' ', text).split()).lower()


def document(path):
    headings = Counter()
    identifiers = Counter()
    links = []
    block = None
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        marker = BLOCK.match(line)
        if marker:
            if marker.group(1).lower() == 'begin' and block is None:
                block = marker.group(2).lower()
            elif marker.group(1).lower() == 'end' and marker.group(2).lower() == block:
                block = None
            continue
        if block:
            continue
        heading = HEADLINE.match(line)
        if heading:
            headings[key(heading.group(1))] += 1
        identifier = re.match(r'^\s*:CUSTOM_ID:\s*(\S+)', line, re.I)
        if identifier:
            identifiers[identifier.group(1)] += 1
        links.extend((number, match.group(1)) for match in LINK.finditer(line))
    return headings, identifiers, links


def unresolved_links(root):
    documents = {path.resolve(): document(path) for path in root.rglob('*.org')}
    failures = []
    checked = 0
    for path, (_, _, links) in documents.items():
        for number, link in links:
            if link.startswith('file:') and '::' in link:
                filename, option = link[5:].split('::', 1)
                target = (path.parent / unquote(filename)).resolve()
            elif link.startswith(('*', '#')):
                target, option = path, link
            else:
                continue
            if not option.startswith(('*', '#')):
                continue
            checked += 1
            if target not in documents:
                failures.append((path, number, link))
                continue
            headings, identifiers, _ = documents[target]
            matches = headings[key(option[1:])] if option[0] == '*' else identifiers[option[1:]]
            if matches != 1:
                failures.append((path, number, link))
    return checked, failures


def main():
    root = Path(sys.argv[1]).resolve()
    checked, failures = unresolved_links(root)
    for path, number, link in failures:
        print(f'{path.relative_to(root)}:{number}: {link}')
    print(f'checked={checked} unresolved={len(failures)}')
    return int(bool(failures) or checked == 0)


if __name__ == '__main__':
    sys.exit(main())
