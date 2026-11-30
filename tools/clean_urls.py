#!/usr/bin/env python3
"""Rewrite every internal *.html URL in the site to its clean (extensionless) form.

  /index.html            -> /
  /areas-we-serve/index.html -> /areas-we-serve/
  /office-cleaning-milwaukee-wi.html -> /office-cleaning-milwaukee-wi

Relative links are resolved against each file's own URL and written back as
root-relative paths ("/areas-we-serve/franklin-wi"), so they work from any page.
Absolute links on the production domain stay absolute (canonical, og:url, JSON-LD,
sitemap). Idempotent: running it twice changes nothing.
"""
import pathlib
import re
from urllib.parse import urljoin, urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOMAIN = "https://commercialcleaningmilwaukee.com"

# Attribute values and JSON-LD string values that may hold a URL.
ATTR_RE = re.compile(r'(\b(?:href|content|value)=")([^"]+)(")')
JSON_RE = re.compile(r'("(?:@id|url|item)"\s*:\s*")([^"]+)(")')
XML_RE = re.compile(r"(<loc>)([^<]+)(</loc>)")
TEXT_URL_RE = re.compile(re.escape(DOMAIN) + r"/[^\s)\"'<>]*")


def clean_path(path: str) -> str:
    if path.endswith("/index.html"):
        return path[: -len("index.html")]
    if path.endswith(".html"):
        return path[: -len(".html")]
    return path


def rewrite(url: str, page_url: str) -> str:
    if url.startswith(("mailto:", "tel:", "#", "data:", "javascript:")):
        return url
    parts = urlsplit(url)
    if parts.scheme and not url.startswith(DOMAIN):
        return url  # external site
    if not parts.path.endswith(".html"):
        return url
    absolute = urljoin(page_url, url)
    a = urlsplit(absolute)
    new_path = clean_path(a.path)
    tail = (f"?{a.query}" if a.query else "") + (f"#{a.fragment}" if a.fragment else "")
    if url.startswith(DOMAIN):
        return DOMAIN + new_path + tail
    return new_path + tail


def page_url_for(path: pathlib.Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    return f"{DOMAIN}/{rel}"


def process(path: pathlib.Path) -> int:
    text = path.read_text(encoding="utf-8")
    page_url = page_url_for(path)
    count = 0

    def sub(m):
        nonlocal count
        new = rewrite(m.group(2), page_url)
        if new != m.group(2):
            count += 1
        return m.group(1) + new + m.group(3)

    if path.suffix == ".html":
        text = ATTR_RE.sub(sub, text)
        text = JSON_RE.sub(sub, text)
    elif path.suffix == ".xml":
        text = XML_RE.sub(sub, text)
    elif path.suffix in (".txt", ".js"):
        def tsub(m):
            nonlocal count
            new = rewrite(m.group(0), page_url)
            if new != m.group(0):
                count += 1
            return new
        text = TEXT_URL_RE.sub(tsub, text)
    if count:
        path.write_text(text, encoding="utf-8")
    return count


def main():
    files = [p for p in ROOT.rglob("*") if p.suffix in (".html", ".xml", ".txt")
             and ".git" not in p.parts and "tests" not in p.parts and "tools" not in p.parts]
    total = 0
    for p in sorted(files):
        n = process(p)
        total += n
        if n:
            print(f"{n:4d}  {p.relative_to(ROOT)}")
    print(f"total rewrites: {total}")


if __name__ == "__main__":
    main()
