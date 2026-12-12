import re

from preprocess import FENCE, INLINE_CODE, ORG_INLINE, ORG_TARGET, unsupported_kinds


GRID = re.compile(r'<div\b[^>]*\bgrid\s+cards\b', re.I)
HTML = re.compile(r'</?[A-Za-z][A-Za-z0-9-]*(?:\s[^>]*)?\s*/?>')
HTML_PAIR = re.compile(r'<([A-Za-z][A-Za-z0-9-]*)(?:\s[^>]*)?>.*?</\1\s*>', re.I)
KEYS = re.compile(r'\+\+[^\n]+?\+\+')
TAB = re.compile(r'^\s*===\s+"')


def protect(source, origins=None, locations=None):
    lines = source.splitlines(keepends=True)
    replacements = {}
    index = 0
    fence = None
    location_tokens = {}

    def mark(line, line_index):
        if origins is None or line_index >= len(origins) or origins[line_index] not in locations:
            return line
        number = origins[line_index]
        name = f'MD2ORGLOCATION{number:08d}END'
        while name in source:
            name += 'X'
        location_tokens[name] = number
        if re.match(r'^[ \t]*:{3,}[ \t]+\{\.md2org-admonition\b', line):
            return re.sub(r'(kind="[^"]*)', lambda match: match.group() + name, line, count=1)
        ending = '\n' if line.endswith('\n') else ''
        body = line[:-1] if ending else line
        attr = re.search(r'(\s+\{\s*#[^}]+\}\s*)$', body)
        if attr:
            return body[:attr.start()] + name + body[attr.start():] + ending
        if body.rstrip().endswith('|'):
            position = body.rfind('|')
            return body[:position] + name + body[position:] + ending
        return body + name + ending

    def token(value):
        number = len(replacements)
        name = f'MD2ORGPROTECTED{number:08d}END'
        while name in source or name in replacements:
            number += 1
            name = f'MD2ORGPROTECTED{number:08d}END'
        replacements[name] = value
        return name

    def example(block, start):
        body = ''.join(mark(line, start + offset) for offset, line in enumerate(block))
        if body and not body.endswith('\n'):
            body += '\n'
        body = re.sub(r'(?m)^(?=,*(?:\*|#\+))', ',', body)
        return '#+begin_example\n' + body + '#+end_example'

    output = []
    while index < len(lines):
        line = lines[index]
        if index == 0 and line.strip() == '---':
            end = next((i + 1 for i in range(1, len(lines)) if lines[i].strip() in ('---', '...')), len(lines))
            output.append('\n' + token(example(lines[:end], 0)) + '\n\n')
            index = end
            continue
        marker = FENCE.match(line)
        if fence:
            output.append(mark(line, index))
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not marker.group(2).strip():
                fence = None
            index += 1
            continue
        if marker:
            fence = marker.group(1)
            if marker.group(2).strip().split(' ', 1)[0].lower() == 'mermaid':
                start = index
                index += 1
                while index < len(lines):
                    end = FENCE.match(lines[index])
                    index += 1
                    if end and end.group(1)[0] == fence[0] and len(end.group(1)) >= len(fence) and not end.group(2).strip():
                        break
                output.append('\n' + token(example(lines[start:index], start)) + '\n\n')
                fence = None
                continue
            output.append(mark(line, index))
            index += 1
            continue
        if re.match(r'^[ \t]*:{3,}[ \t]+\{\.md2org-admonition\b', line):
            output.append(mark(line, index))
            index += 1
            continue
        if GRID.search(line):
            start = index
            index += 1
            while index < len(lines) and not re.search(r'</div\s*>', lines[index], re.I):
                index += 1
            if index < len(lines):
                index += 1
            output.append('\n' + token(example(lines[start:index], start)) + '\n\n')
            continue
        opening = re.match(r"^\s*<([A-Za-z][A-Za-z0-9-]*)(?:\s[^>]*)?>\s*$", line)
        if opening:
            name = re.escape(opening.group(1))
            tags = re.compile(r"</?" + name + r"(?:\s[^>]*)?>", re.I)
            depth = 1
            end = index + 1
            while end < len(lines) and depth:
                for match in tags.finditer(lines[end]):
                    depth += -1 if match.group().startswith("</") else 1
                end += 1
            if depth == 0:
                output.append('\n' + token(example(lines[index:end], index)) + '\n\n')
                index = end
                continue
        if TAB.match(line):
            start = index
            indent = len(line) - len(line.lstrip())
            index += 1
            while index < len(lines) and (not lines[index].strip() or len(lines[index]) - len(lines[index].lstrip()) >= indent + 4):
                index += 1
            output.append('\n' + ' ' * indent + token(example(lines[start:index], start)) + '\n\n')
            continue
        previous = lines[index - 1] if index else ''
        next_line = lines[index + 1] if index + 1 < len(lines) else ''
        if 'definition list' in unsupported_kinds(next_line, line):
            output.append('\n' + token(example(lines[index:index + 2], index)) + '\n\n')
            index += 2
            continue
        if line.strip() == '$$':
            end = next((i + 1 for i in range(index + 1, len(lines)) if lines[i].strip() == '$$'), len(lines))
            output.append('\n' + token(example(lines[index:end], index)) + '\n\n')
            index = end
            continue
        kinds = unsupported_kinds(INLINE_CODE.sub('', line), previous, line)
        if 'md2org-admonition' in line:
            kinds = [kind for kind in kinds if kind != 'fenced notation']
        if kinds:
            output.append('\n' + token(example([line], index)) + '\n\n')
            index += 1
            continue
        if ORG_INLINE.search(INLINE_CODE.sub('', line)):
            output.append('\n' + token(example([line], index)) + '\n\n')
            index += 1
            continue
        pieces = []
        position = 0
        for code in INLINE_CODE.finditer(line):
            segment = line[position:code.start()]
            segment = ORG_TARGET.sub(lambda match: token(match.group()), segment)
            segment = HTML_PAIR.sub(lambda match: token(match.group()), segment)
            segment = HTML.sub(lambda match: token(match.group()), segment)
            pieces.append(KEYS.sub(lambda match: token(match.group()), segment))
            pieces.append(code.group())
            position = code.end()
        segment = ORG_TARGET.sub(lambda match: token(match.group()), line[position:])
        segment = HTML_PAIR.sub(lambda match: token(match.group()), segment)
        segment = HTML.sub(lambda match: token(match.group()), segment)
        pieces.append(KEYS.sub(lambda match: token(match.group()), segment))
        output.append(mark(''.join(pieces), index))
        index += 1
    if origins is not None:
        return ''.join(output), replacements, location_tokens
    return ''.join(output), replacements


def restore(output, replacements):
    for name, value in replacements.items():
        output = output.replace(name, value)
    return output
