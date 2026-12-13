import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []
        self.json_scripts = []
        self.in_json = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        self.in_json = tag == 'script' and attrs.get('type') == 'application/ld+json'
    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_json = False
    def handle_data(self, data):
        if self.in_json:
            self.json_scripts.append(json.loads(data))

def ratio(a, b):
    def luminance(s):
        rgb = [int(s[i:i+2], 16) / 255 for i in (1, 3, 5)]
        rgb = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
        return sum(x*y for x, y in zip(rgb, (0.2126, 0.7152, 0.0722)))
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi + .05) / (lo + .05)

css = Path('assets/orgsite.css').read_text()
js = Path('assets/orgsite.js').read_text()
assert "searchText:(entry.title+' '+entry.text).toLowerCase()" in js and "entry.searchText.includes(query)" in js and "entry.text" not in js.split("async function update(){", 1)[1], "search text must be normalized once at index load"
assert "matches.forEach(" in js and "matches.slice(" not in js and "resultLimit" not in js, "all search results must be displayed"
for event in ("focus", "pointerenter"):
    assert re.search(r"\binput\s*\.\s*addEventListener\s*\(\s*[\x27\x22]" + event + r"[\x27\x22]\s*,", js), f"missing search {event} prefetch listener"
assert len(css.encode()) + len(js.encode()) <= 60000
blocks = re.findall(r'--bg:(#[\da-fA-F]{6});--surface:(#[\da-fA-F]{6});--text:(#[\da-fA-F]{6});--muted:(#[\da-fA-F]{6});--line:(#[\da-fA-F]{6});--control-border:(#[\da-fA-F]{6});--brand:(#[\da-fA-F]{6});--link:(#[\da-fA-F]{6});--focus:(#[\da-fA-F]{6})', css)
assert len(blocks) == 3
mobile_toc_rules = [body for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
                    if re.search(r"(?<![\w-])\.mobile-toc(?![\w-])", selector)]
mobile_toc_borders = [value.strip() for body in mobile_toc_rules
                      for _, value in re.findall(r"(?:^|;)\s*(border(?:-(?:top|right|bottom|left))?(?:-color)?)\s*:\s*([^;]+)", body)]
assert mobile_toc_borders and all("var(--control-border)" in value for value in mobile_toc_borders), "mobile-toc border must use --control-border in every rule"
for bg, surface, text, muted, line, border, brand, link, focus in blocks:
    for background in (bg, surface):
        for foreground in (text, muted, link):
            assert ratio(foreground, background) >= 4.5
        for foreground in (border, focus):
            assert ratio(foreground, background) >= 3
page = Page()
page.feed((Path(os.environ.get('ORGSITE_TEST_PREVIEW', '/tmp/orgsite-t05-preview')) / 'index.html').read_text())
assert page.json_scripts and len(page.json_scripts[0]['@graph']) == 2
assert any(tag == 'link' and a.get('rel') == 'canonical' and a.get('href') == 'https://example.test/docs/guide/test/' for tag, a in page.elements)
assert any(tag == 'link' and a.get('rel') == 'alternate' and a.get('href') == 'index.org.txt' for tag, a in page.elements)
# Canonical links identify the page and do not load a resource.
def local_resources(elements):
    return all(not a.get('href', '').startswith(('http://', 'https://')) for tag, a in elements if tag == 'link' and a.get('rel') != 'canonical')
assert local_resources(page.elements)
assert not local_resources([('link', {'rel': 'stylesheet', 'href': 'https://example.test/style.css'})])
assert all(not a.get('src', '').startswith(('http://', 'https://')) for tag, a in page.elements if tag == 'script')
entries = json.loads((Path(os.environ.get('ORGSITE_TEST_PREVIEW', '/tmp/orgsite-t05-preview')) / 'search.json').read_text())
assert any('needle here' in entry['text'] and entry['url'].endswith('#section') for entry in entries)
assert any('First paragraph' in entry['text'] and entry['url'].endswith('test/') for entry in entries)
print('45 theme assertions passed; 3 palette blocks')
