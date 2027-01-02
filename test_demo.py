"""Verify or reproduce the portable example with the Python standard library."""
from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
ASSETS = ['style.css', 'tour.css', 'orbit.js', 'results.js', 'app.js', 'cohort.js']
NAME = "sql-marketing-attribution.html"
ARCHIVE = HERE / "demo.zip"


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.assets, self.styles, self.scripts = [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        url = a.get("href", "")
        if url.startswith("#"):
            self.refs.append(url[1:])
        if tag == "script" and "src" in a:
            self.scripts.append(a["src"])
        if tag == "link" and a.get("rel") == "stylesheet":
            self.styles.append(url)
        if tag in {"iframe", "object", "embed", "img", "video", "audio"}:
            self.assets.append(tag)


def read(name):
    return (HERE / name).read_text(encoding="utf-8")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def portable():
    page = read("index.html")
    doc = Markup()
    doc.feed(page)
    check(doc.styles + doc.scripts == ASSETS and not doc.assets, "Review the asset list")
    check(len(doc.ids) == len(set(doc.ids)), "Duplicate page IDs")
    check(set(doc.refs) <= set(doc.ids), "Missing walkthrough target")
    scripts, hashes = [], []
    for path in doc.scripts:
        js = read(path)
        check("</script" not in js.lower(), "Unsafe inline script boundary")
        hashes.append("'sha256-" + b64encode(sha256(js.encode()).digest()).decode() + "'")
        scripts.append("<script>" + js + "</script>")
    page, count = re.subn(r'<script [^>]*src="[^"]+"[^>]*></script>', "", page)
    check(count == len(scripts), "Unexpected script list")
    page = page.replace("</body>", "\n".join(scripts) + "\n</body>")
    # Keep scripts hash-restricted. Existing inline style rules are preserved.
    page = page.replace("script-src 'self'", "script-src " + " ".join(hashes), 1)
    css = "\n".join(read(style) for style in doc.styles)
    check(not re.search(r"</style|@import|url\s*\(", css, re.I), "Review style dependencies")
    page, count = re.subn(r'<link rel="stylesheet" href="[^"]+">', "", page)
    check(count == len(doc.styles), "Unexpected stylesheet list")
    if "style-src 'self' 'unsafe-inline'" not in page:
        digest = b64encode(sha256(css.encode()).digest()).decode()
        page = page.replace("style-src 'self'", "style-src 'sha256-" + digest + "'", 1)
    page = page.replace("</head>", "<style>" + css + "</style></head>", 1)
    check("default-src 'none'" in page and "script-src 'sha256-" in page, "Check content policy")
    page = re.sub(r'<details id="snapshot">.*?</details>', '<details id="snapshot"><summary>Bundled snapshot</summary><p>Fictional sample. Download the full playbook for the Python and SQLite rebuild.</p></details>', page, flags=re.S)
    return page.encode("utf-8")


class PortableDemo(unittest.TestCase):
    def test_packaged_copy(self):
        with zipfile.ZipFile(ARCHIVE) as z:
            self.assertEqual(z.namelist(), [NAME])
            self.assertEqual(z.read(NAME), portable(), "Rebuild the portable example after source edits")

    def test_guide(self):
        page = read("index.html")
        self.assertEqual(page.count('class="az-guide"'), 1)
        tour = page.split('class="az-guide"')[1].split("</details>")[0]
        self.assertEqual(tour.count('<a href="#'), 3)
        self.assertIn('demo.zip', read('README.md'))
        self.assertIn("banner.svg", read("README.md"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--build"]:
        payload = portable()
        with zipfile.ZipFile(ARCHIVE, "w") as z:
            z.writestr(zipfile.ZipInfo(NAME), payload, compress_type=zipfile.ZIP_DEFLATED)
    else:
        unittest.main()
