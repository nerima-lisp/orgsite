import csv
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from markdown.extensions.toc import slugify

base, inventory = map(Path, sys.argv[1:3])
with (inventory / "refs.tsv").open() as stream:
    refs = {row[0]: row[2] for row in csv.reader(stream, delimiter="\t") if row[2] != "-"}
with (inventory / "all-md.tsv").open() as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
repos = sorted({row["repo"] for row in rows if row["category"] == "docs-site"})
repo_names = re.compile(r"(?i)(?<![\w-])(?:" + "|".join(map(re.escape, repos)) + r")(?![\w-])")
private = re.compile(r"https?://|(?:[\w-]+\.)+(?:com|net|org|io|dev|jp)\b|/(?:Users|home)/|\b(?:token|password|secret|apikey)\b", re.I)
headings = fenced = excluded = 0
for repo in repos:
    result = subprocess.run(["git", "-C", str(base / (repo + ".git")), "archive", refs[repo], "docs/src/"], capture_output=True)
    if result.returncode:
        raise SystemExit(f"Cannot read snapshot for {repo}")
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as archive:
        for member in archive:
            if not member.isfile() or not member.name.endswith(".md"):
                continue
            source = archive.extractfile(member).read().decode("utf-8")
            fence = None
            for line in source.splitlines():
                marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
                if marker:
                    token = marker.group(1)
                    if fence is None:
                        fence = token
                    elif token[0] == fence[0] and len(token) >= len(fence):
                        fence = None
                    continue
                heading = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
                if not heading:
                    continue
                if fence:
                    fenced += 1
                    continue
                headings += 1
                title = heading.group(1)
                expected = slugify(title, "-")
                naive = title.lower().replace(" ", "-")
                if expected != naive:
                    if repo_names.search(title) or private.search(title) or "\t" in title:
                        excluded += 1
                    else:
                        print(f"{title}\t{expected}")
print(f"repositories={len(repos)} headings={headings} fenced={fenced} excluded={excluded}", file=sys.stderr)
