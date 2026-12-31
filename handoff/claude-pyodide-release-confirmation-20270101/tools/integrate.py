#!/usr/bin/env python3
"""Put the common site header, stylesheet and analytics tag of the current page onto the candidate page.

usage: python3 integrate.py <candidate index.html> <current public/simulate/index.html> <new index.html>
Only index.html changes; it is not part of the release ledger, so the release id stays the same."""
import re
import sys
from pathlib import Path

candidate, current, out = map(Path, sys.argv[1:4])
page, old = candidate.read_text(encoding="utf-8"), current.read_text(encoding="utf-8")


def one(pattern, text, name):
    found = re.findall(pattern, text, re.S)
    if len(found) != 1:
        raise SystemExit(f"STOP: expected exactly one {name}, found {len(found)}")
    return found[0]


def once(text, before, after):
    if text.count(before) != 1:
        raise SystemExit(f"STOP: anchor not unique: {before!r}")
    return text.replace(before, after)


header = one(r'<header class="spe-site-header">.*?</header>', old, "site header")
analytics = one(r"<!-- Cloudflare Web Analytics -->.*?<!-- End Cloudflare Web Analytics -->", old, "analytics block")
sheet = one(r'<link rel="stylesheet" href="[^"]*site-ui-v1\.css">', old, "common stylesheet link")

page = once(page, "<style>", sheet + "\n<style>")
page = once(page, "main,nav{max-width:900px;margin:auto;padding:1rem}nav{display:flex;gap:1rem;flex-wrap:wrap}",
            "main{margin:auto}")
# The common stylesheet paints #run dark and stretches selects; keep the label readable and the selects compact.
page = once(page, "</style>", ".spe-simulate #run{color:#fff}.spe-simulate #run:disabled{opacity:.55}"
            ".spe-simulate select{width:auto}\n</style>")
nav = one(r'<nav aria-label="[^"]*">.*?</nav>', page, "candidate navigation")
page = once(page, nav, '<body class="spe-simulate">\n' + header)
page = once(page, "</html>", analytics + "\n</body>\n</html>")
out.write_text(page, encoding="utf-8")
print("written", out)
