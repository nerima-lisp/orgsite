import argparse
import re
import sys
import unicodedata
from pathlib import Path


FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
HEADING = re.compile(r'^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$')
ADMONITION = re.compile(r'^ {0,3}!!!\s+([\w-]+)(?:\s+"([^"]*)")?\s*$')
EXPLICIT_ID = re.compile(r'\s*\{#([^}]+)\}\s*$')
INLINE_CODE = re.compile(r'(`+)(.*?)(?<!`)\1(?!`)')


def slug(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '-', text)


def preprocess(source):
    output = []
    findings = []
    fence = None
    in_admonition = False
    for number, original in enumerate(source.splitlines(keepends=True), 1):
        line = original
        if in_admonition:
            if line.strip() and not line.startswith('    '):
                output.append(':::\n\n')
                in_admonition = False
            elif line.strip():
                line = line[4:]
        match = FENCE.match(line)
        if fence:
            output.append(line)
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) and not match.group(2).strip():
                fence = None
            continue
        if match:
            fence = match.group(1)
            if match.group(2).strip().split(' ', 1)[0].lower() == 'mermaid':
                findings.append((number, 'Mermaid'))
            output.append(line)
            continue
        match = ADMONITION.match(line.rstrip('\r\n'))
        if match and not in_admonition:
            kind, title = match.groups()
            output.append(f'::: {{.md2org-admonition kind="{kind}" title="{title or ""}"}}\n')
            in_admonition = True
            continue
        heading = HEADING.match(line.rstrip('\r\n'))
        if heading:
            title = heading.group(2)
            if not EXPLICIT_ID.search(title) and not slug(title):
                findings.append((number, 'empty heading slug'))
        visible = INLINE_CODE.sub('', line)
        if re.match(r'^\s*===\s+"', visible):
            findings.append((number, 'content tabs'))
        if re.search(r'<div\b[^>]*\bgrid\s+cards\b', visible, re.I):
            findings.append((number, 'grid cards'))
        elif re.search(r'</?[A-Za-z][A-Za-z0-9-]*(?:\s[^>]*)?\s*/?>', visible):
            findings.append((number, 'HTML'))
        if re.search(r'\+\+[^\n]+?\+\+', visible):
            findings.append((number, 'keys'))
        output.append(line)
    if in_admonition:
        if output and not output[-1].endswith(('\n', '\r')):
            output.append('\n')
        output.append(':::\n')
    return ''.join(output), findings


def format_findings(path, findings):
    return ''.join(f'{path}:{line}: {syntax}\n' for line, syntax in findings)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('path', type=Path)
    args = parser.parse_args()
    source = args.path.read_text(encoding='utf-8')
    converted, findings = preprocess(source)
    sys.stdout.write(converted)
    sys.stderr.write(format_findings(args.path, findings))


if __name__ == '__main__':
    main()
