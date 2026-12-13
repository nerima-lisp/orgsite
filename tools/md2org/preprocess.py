import argparse
import re
import sys
import unicodedata
from pathlib import Path


FENCE = re.compile(r'^[ \t]*(`{3,}|~{3,})(.*)$')
HEADING = re.compile(r'^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$')
ADMONITION = re.compile(r'^\s*(?:!!!|\?\?\?\+?)\s+([\w-]+)(?:\s+(?:inline|end))*\s*(?:"(.*)")?\s*$')
EXPLICIT_ID = re.compile(r'\s*\{\s*#([^\s}]+)\s*\}\s*$')
INLINE_CODE = re.compile(r'(`+)(.*?)(?<!`)\1(?!`)')
ORG_TARGET = re.compile(r'<<<[^<>\n]+>>>|<<[^<>\n]+>>')
ORG_INLINE = re.compile(r'\[\[[^\n]+?\]\]|@@[^\n]+?@@|\{\{\{[^\n]+?\}\}\}|(?<!~)~[^~\s]+~(?!~)')
ORG_EMPHASIS = re.compile(r'(?<![\w/>])/(?!/)[^/\s]+/(?![\w/<])|(?<![\w=])=[^=\s]+=(?![\w=])|(?<![\w+])\+[^+\s]+\+(?![\w+])')


def unsupported_kinds(line, previous='', original=None):
    kinds = []
    patterns = (
        ('table of contents', r'^\s*\[TOC\]\s*$'),
        ('HTML comment', r'<!--|-->'),
        ('math', r'(?<!\\)(?:\$\$[^$\n]*\$\$|\$[^$\n]+\$|^\s*\$\$\s*$)'),
        ('fenced notation', r'^[ \t]*:::[ \t]+\S'),
        ('mark', r'==[^=\n]+=='),
        ('superscript', r'\^[^\^\s]+\^'),
        ('subscript', r'(?<=\w)~[^~\s]+~(?=\w)'),
    )
    for kind, pattern in patterns:
        if re.search(pattern, line, re.I):
            kinds.append(kind)
    if re.match(r'^\s*:\s+\S', line if original is None else original) and previous.strip():
        kinds.append('definition list')
    return kinds


def slug(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '-', text)


# Shared with filter.lua through MD2ORG_CONFIG, so the ranges have one owner.
CJK_RANGES = (
    (0x1100, 0x11FF),
    (0x2E80, 0x9FFF),
    (0xAC00, 0xD7AF),
    (0xF900, 0xFAFF),
    (0xFE30, 0xFE4F),
    (0xFF00, 0xFFEF),
    (0x1B000, 0x1B16F),
    (0x20000, 0x2FA1F),
    (0x30000, 0x323AF),
)


def is_cjk(character):
    if not character or character.isspace():
        return False
    code = ord(character)
    return any(start <= code <= end for start, end in CJK_RANGES)


def inline_code_boundaries(line):
    """Return the CJK-adjacent spans and the unfixable warning reasons on a line.

    Each span is (content, left_neighbor, right_neighbor), with None where no
    space is needed.  The second return value is true when the line was flagged
    for a reason that spacing the code cannot fix, so its warning must be kept.
    """
    spans = []
    other = False
    for code in INLINE_CODE.finditer(line):
        content = code.group(2)
        if content.startswith(' ') and content.endswith(' ') and content.strip(' '):
            content = content[1:-1]
        preceding = line[code.start() - 1:code.start()] if code.start() else ''
        following = line[code.end():code.end() + 1]
        left_neighbor = right_neighbor = None
        if content and (content[0].isspace() or content[-1].isspace()):
            other = True
        if '=' in code.group(2) and '~' in code.group(2):
            other = True
        if preceding and not preceding.isspace() and preceding not in '-(\x27\x22{':
            if is_cjk(preceding):
                left_neighbor = preceding
            else:
                other = True
        if following and not following.isspace() and following not in '-.,:!?;\x27\x22)}[\\':
            if is_cjk(following):
                right_neighbor = following
            else:
                other = True
        if left_neighbor is not None or right_neighbor is not None:
            spans.append((content, left_neighbor, right_neighbor))
    return spans, other


def preprocess(source, with_origins=False):
    class Output(list):
        def append(self, text):
            super().append((text, number))

        def synthetic(self, text):
            super().append((text, None))

    output = Output()
    findings = []
    fence = None
    stack = []
    unsupported = None
    front_matter = False
    paragraph_list = False
    runs = re.findall(r'`+', source)
    example_marker = '`' * max(3, max((len(run) for run in runs), default=0) + 1)

    def close():
        _, indent, marker = stack.pop()
        if output and not output[-1][0].endswith(('\n', '\r')):
            output.synthetic('\n')
        output.synthetic(' ' * indent + marker + '\n')

    lines = source.splitlines(keepends=True)
    setext_h1_lines = set()
    for index, candidate in enumerate(lines):
        if re.match(r"^ {0,3}=+[ \t]*$", candidate.rstrip("\r\n")):
            start = index - 1
            while start >= 0 and lines[start].strip() and not re.match(r"^ {0,3}(?:#{1,6}\s|[-+*]\s|[0-9]+[.)]\s|>|`{3,}|~{3,})", lines[start]):
                setext_h1_lines.add(start + 1)
                start -= 1
    for number, original in enumerate(lines, 1):
        leading = len(original) - len(original.lstrip(' \t'))
        line = original[:leading].expandtabs(4) + original[leading:]
        if number == 1 and line.strip() == '---':
            front_matter = True
            findings.append((number, 'front matter'))
            output.append(line)
            continue
        if front_matter:
            output.append(line)
            if line.strip() in ('---', '...'):
                front_matter = False
            continue
        indent = len(line) - len(line.lstrip(' '))
        if not re.match(r'^(?: {0,3})(?:[-+*]|[0-9]+[.)])(?=\s)', line):
            paragraph_list = False
        if unsupported is not None:
            base, prefix = unsupported
            if not line.strip() or indent >= base + 4:
                output.append(' ' * prefix + line[base:] if line.strip() else line)
                continue
            output.synthetic(' ' * prefix + example_marker + '\n')
            unsupported = None
        if not fence and line.strip():
            while stack and indent < stack[-1][0] + 4:
                close()
                output.synthetic('\n')
        if stack and line.strip():
            line = line[4 * len(stack):]
        marker = FENCE.match(line)
        if fence:
            output.append(line)
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not marker.group(2).strip():
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            if marker.group(2).strip().split(' ', 1)[0].lower() == 'mermaid':
                findings.append((number, 'Mermaid'))
            output.append(line)
            continue
        match = ADMONITION.match(line.rstrip('\r\n'))
        if match:
            kind, title = match.groups()
            if kind not in ('note', 'tip', 'warning', 'danger', 'info'):
                findings.append((number, 'unsupported admonition ' + kind))
            title = (title or '').replace('\\"', '"')
            relative_indent = max(0, indent - 4 * len(stack))
            delimiter = ':' * (3 + len(stack))
            if '"' in title:
                attribute = 'titlehex="' + title.encode().hex() + '"'
            else:
                attribute = 'title="' + title + '"'
            output.append(' ' * relative_indent + f'{delimiter} {{.md2org-admonition kind="{kind}" {attribute}}}\n')
            stack.append((indent, relative_indent, delimiter))
            continue
        if re.match(r'^\s*(?:!!!|\?\?\?\+?)(?:\s|$)', line):
            prefix = max(0, indent - 4 * len(stack))
            findings.append((number, 'unsupported admonition'))
            output.append(' ' * prefix + example_marker + '\n')
            output.append(line)
            unsupported = (indent, prefix)
            continue
        previous = lines[number - 2] if number > 1 else ''
        list_marker = re.match(r'^( {0,3})([-+*]|[0-9]+[.)])(?=\s)', line)
        if (list_marker and (paragraph_list or (previous.strip() and not previous.startswith((' ', '\t'))
                and not re.match(r'^(?:#{1,6}\s|[-+*]\s|[0-9]+[.)]\s|>|:::)', previous)))):
            paragraph_list = True
            start, end = list_marker.span(2)
            marker = list_marker.group(2)
            line = line[:start] + marker[:-1] + '\\' + marker[-1] + line[end:]
        heading = HEADING.match(line.rstrip('\r\n'))
        if heading:
            title = heading.group(2)
            if len(heading.group(1)) >= 4:
                findings.append((number, 'unsupported heading level'))
            if not EXPLICIT_ID.search(title) and not slug(title):
                findings.append((number, 'empty heading slug'))
        for code in INLINE_CODE.finditer(line):
            content = code.group(2)
            if content.startswith(' ') and content.endswith(' ') and content.strip(' '):
                content = content[1:-1]
            preceding = line[code.start() - 1:code.start()] if code.start() else ''
            following = line[code.end():code.end() + 1]
            if (preceding == "[" and not (heading and len(heading.group(1)) == 1)
                    and number not in setext_h1_lines
                    and line[code.start() - 2:code.start() - 1] not in ("!", "\\")
                    and "[" not in content and "]" not in content
                    and re.match(r"\]\([^\s<>()>\\]+(?:[ \t]+(?:\x22[^\x22\n]*\x22|\x27[^\x27\n]*\x27))?\)", line[code.end():])):
                preceding = following = ""
            if ((preceding and not preceding.isspace() and preceding not in '-(\x27\x22{')
                    or (content and (content[0].isspace() or content[-1].isspace()))
                    or ('=' in code.group(2) and '~' in code.group(2))
                    or (following and not following.isspace() and following not in '-.,:!?;\x27\x22)}[\\')):
                findings.append((number, 'inline code needs manual review'))
                break
        visible = INLINE_CODE.sub('', line)
        findings.extend((number, kind) for kind in unsupported_kinds(visible, previous, line))
        if ORG_INLINE.search(visible):
            findings.append((number, 'Org syntax'))
        if ORG_EMPHASIS.search(re.sub(r'\]\([^)]*\)', ']', visible)):
            findings.append((number, 'Org emphasis'))
        if ORG_TARGET.search(visible):
            findings.append((number, 'Org target'))
            visible = ORG_TARGET.sub('', visible)
        if re.match(r'^\s*===\s+"', visible):
            findings.append((number, 'content tabs'))
        if re.search(r'<div\b[^>]*\bgrid\s+cards\b', visible, re.I):
            findings.append((number, 'grid cards'))
        elif re.search(r'</?[A-Za-z][A-Za-z0-9-]*(?:\s[^>]*)?\s*/?>', visible):
            findings.append((number, 'HTML'))
        if re.search(r'\+\+[^\n]+?\+\+', visible):
            findings.append((number, 'keys'))
        output.append(line)
    if unsupported is not None:
        if output and not output[-1][0].endswith(('\n', '\r')):
            output.synthetic('\n')
        output.synthetic(' ' * unsupported[1] + example_marker + '\n')
    while stack:
        close()
    prepared = ''.join(text for text, _ in output)
    if not with_origins:
        return prepared, findings
    origins = []
    current = None
    at_start = True
    for text, origin in output:
        for char in text:
            if at_start:
                current = origin
                at_start = False
            if char == '\n':
                origins.append(current)
                at_start = True
    if not at_start:
        origins.append(current)
    return prepared, findings, origins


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
