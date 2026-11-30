#!/usr/bin/env python3
"""Build /areas-we-serve/<slug>-wi pages from tools/city_data.py + tools/city_template.html,
then sync every place that lists the cities: areas hub, footer column on all pages,
"Serving businesses across Greater Milwaukee" chips on service pages, sitemap.xml, llms.txt.

    python3 tools/build_city_pages.py
"""
import datetime
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from city_data import CITIES  # noqa: E402

DOMAIN = "https://commercialcleaningmilwaukee.com"
BUSINESS_ID = DOMAIN + "/#business"
TODAY = datetime.date.today().isoformat()
BY_SLUG = {c["slug"]: c for c in CITIES}
SERVICES = [
    ("Office Cleaning", "/office-cleaning-milwaukee-wi"),
    ("Janitorial Services", "/janitorial-services-milwaukee-wi"),
    ("Medical Office Cleaning", "/medical-office-cleaning-milwaukee-wi"),
    ("Industrial Cleaning", "/industrial-cleaning-milwaukee-wi"),
    ("Floor Care &amp; Stripping", "/floor-care-milwaukee-wi"),
]


def url(c):
    return f"{DOMAIN}/areas-we-serve/{c['slug']}-wi"


def text(s):
    """Plain text for JSON-LD (strip tags, unescape entities)."""
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def chip(c):
    return f'<a class="chip" href="/areas-we-serve/{c["slug"]}-wi">{c["name"]}</a>'


def jsonld(c):
    service = {
        "@context": "https://schema.org", "@type": "Service",
        "serviceType": "Commercial cleaning", "name": f"Commercial Cleaning in {c['name']}, WI",
        "description": text(c["desc"]),
        "provider": {"@type": "CleaningService", "@id": BUSINESS_ID, "name": "Milwaukee Commercial Cleaning"},
        "areaServed": {"@type": "City", "name": f"{c['name']}, WI"},
        "url": url(c),
    }
    crumbs = {
        "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Areas We Serve", "item": DOMAIN + "/areas-we-serve/"},
            {"@type": "ListItem", "position": 3, "name": c.get("crumb", c["name"]), "item": url(c)},
        ]}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": text(q), "acceptedAnswer": {"@type": "Answer", "text": text(a)}}
        for q, a in c["faqs"]]}
    return "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>'
                     for x in (service, crumbs, faq))


def main_html(c):
    n = c["name"]
    h1 = c.get("h1", f"Commercial Cleaning in {n}, WI")
    areas = "\n".join(f"    <h3>{t}</h3>\n    <p>{d}</p>" for t, d in c["areas"])
    intro = "\n".join(f"    <p>{p}</p>" for p in c["intro"])
    how = "\n".join(f"    <p>{p}</p>" for p in c["how"])
    buildings = "".join(f"<li>{b}</li>" for b in c["buildings"])
    services = "".join(f'<a class="chip" href="{u}">{t}</a>' for t, u in SERVICES)
    faqs = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in c["faqs"])
    near = "".join(chip(BY_SLUG[s]) for s in c["neighbors"])
    return f"""<section class="page-hero">
  <div class="container">
    <div class="crumbs"><a href="/">Home</a> / <a href="/areas-we-serve/">Areas We Serve</a> / {c.get('crumb', n)}</div>
    <h1>{h1}</h1>
    <p>{c['hero']}</p>
    <a class="btn btn-quote" href="#quote">Get a Free {n} Quote</a>
    <a class="btn btn-light" href="tel:+12622162462">Call (262) 216-2462</a>
  </div>
</section>
<section class="section">
  <div class="container prose">
    <h2>{c['intro_h2']}</h2>
{intro}
    <h2>{c['areas_h2']}</h2>
{areas}
    <h2>Buildings we clean in {n}</h2>
    <ul class="feature-list">{buildings}</ul>
    <h2>{c['how_h2']}</h2>
{how}
    <h2>Services available in {n}</h2>
    <p>Every one of our core programs is available throughout {n}. Not sure what you need? Start with our <a href="/commercial-cleaning-cost-milwaukee-wi">pricing guide</a>.</p>
    <div class="chips">{services}</div>
    <h2>{n} cleaning questions</h2>
    <div class="faq">{faqs}</div>
    <h2>Nearby areas we also serve</h2>
    <div class="chips">{near}<a class="chip" href="/areas-we-serve/">All service areas</a></div>
  </div>
</section>"""


def build_pages():
    tpl = (ROOT / "tools/city_template.html").read_text()
    for c in CITIES:
        page = (tpl.replace("{{JSONLD}}", jsonld(c))
                   .replace("{{MAIN}}", main_html(c))
                   .replace("{{TITLE}}", c["title"])
                   .replace("{{DESC}}", c["desc"])
                   .replace("{{URL}}", url(c))
                   .replace("{{MAPQ}}", c["name"].replace(" ", "+") + ",+WI")
                   .replace("{{NAME}}", c["name"]))
        assert "{{" not in page, c["slug"]
        (ROOT / f"areas-we-serve/{c['slug']}-wi.html").write_text(page)
    print(f"built {len(CITIES)} city pages")


def all_pages():
    return [p for p in ROOT.rglob("*.html") if not any(x in p.parts for x in (".git", "tests", "tools"))]


def sync_links():
    footer = "".join(f'<a href="/areas-we-serve/{c["slug"]}-wi">{c["name"]}</a>' for c in CITIES)
    chips = "".join(chip(c) for c in CITIES)
    n_footer = n_chips = 0
    for p in all_pages() + [ROOT / "tools/city_template.html"]:
        s = p.read_text()
        s2 = re.sub(r'(<h3>Areas We Serve</h3>\s*\n\s*)(?:<a href="/areas-we-serve/[^"]+">[^<]*</a>)+',
                    lambda m: m.group(1) + footer, s)
        n_footer += s2 != s
        s3 = re.sub(r'(<div class="chips">\s*\n\s*)(?:<a class="chip" href="/areas-we-serve/[^"]+">[^<]*</a>)+(\s*\n\s*</div>)',
                    lambda m: m.group(1) + chips + m.group(2), s2)
        n_chips += s3 != s2
        if s3 != s:
            p.write_text(s3)
    print(f"footer updated on {n_footer} pages, city chips on {n_chips} pages")

    # areas hub
    hub = ROOT / "areas-we-serve/index.html"
    s = hub.read_text()
    cards = "".join(
        f'\n      <div class="card"><div class="ic">📍</div><h3>{c["name"]}</h3>\n'
        f'      <p>{c["hero"].split(". ")[0].rstrip(".")}.</p>\n'
        f'      <a class="more" href="/areas-we-serve/{c["slug"]}-wi">{c["name"]} cleaning →</a></div>'
        for c in CITIES)
    s = re.sub(r'(<div class="grid grid-3">).*?(</div>\n</div></section>)', lambda m: m.group(1) + cards + m.group(2), s, count=1, flags=re.S)
    hub.write_text(s)


def sync_sitemap():
    sm = ROOT / "sitemap.xml"
    s = sm.read_text()
    for c in CITIES:
        if url(c) + "<" not in s:
            s = s.replace("</urlset>", f"  <url><loc>{url(c)}</loc><lastmod>{TODAY}</lastmod><priority>0.8</priority></url>\n</urlset>")
    sm.write_text(s)
    llms = ROOT / "llms.txt"
    t = llms.read_text()
    t = re.sub(r"- Milwaukee, Greenfield.*", "- " + ", ".join(c["name"] for c in CITIES), t)
    llms.write_text(t)


if __name__ == "__main__":
    build_pages()
    sync_links()
    sync_sitemap()
