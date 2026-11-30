#!/usr/bin/env python3
"""Build /resources/ (hub + articles) from tools/resources_data.py using the shared
one-level-deep page template. Also adds the hub/articles to sitemap.xml and llms.txt.

    python3 tools/build_resources.py
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from resources_data import ARTICLES  # noqa: E402

DOMAIN = "https://commercialcleaningmilwaukee.com"
BIZ = {"@type": "CleaningService", "@id": DOMAIN + "/#business", "name": "Milwaukee Commercial Cleaning"}
OUT = ROOT / "resources"


def text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def ld(*objs):
    return "\n".join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in objs)


def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def render(tpl, *, title, desc, url, jsonld, main):
    page = (tpl.replace('<body data-city="{{NAME}}">', "<body>")
               .replace("{{JSONLD}}", jsonld).replace("{{MAIN}}", main)
               .replace("{{TITLE}}", title).replace("{{DESC}}", desc).replace("{{URL}}", url)
               .replace("{{MAPQ}}", "Milwaukee,+WI").replace("{{NAME}}", "Milwaukee"))
    assert "{{" not in page
    return page


def main():
    tpl = (ROOT / "tools/city_template.html").read_text()
    OUT.mkdir(exist_ok=True)
    hub_url = DOMAIN + "/resources/"
    for a in ARTICLES:
        url = f"{DOMAIN}/resources/{a['slug']}"
        article = {"@context": "https://schema.org", "@type": "Article", "headline": text(a["title"]),
                   "description": text(a["desc"]), "datePublished": a["date"], "dateModified": a["date"],
                   "author": BIZ, "publisher": BIZ, "mainEntityOfPage": url,
                   "image": DOMAIN + "/assets/og-image.jpg"}
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in a["faqs"]]}
        faqs_html = "".join(f"<details><summary>{q}</summary><p>{ans}</p></details>" for q, ans in a["faqs"])
        main_html = f"""<section class="page-hero">
  <div class="container">
    <div class="crumbs"><a href="/">Home</a> / <a href="/resources/">Resources</a> / Article</div>
    <h1>{a['title']}</h1>
    <p>{a['summary']}</p>
    <a class="btn btn-quote" href="#quote">Get a Free Quote</a>
    <a class="btn btn-light" href="tel:+12622162462">Call (262) 216-2462</a>
  </div>
</section>
<section class="section">
  <article class="container prose">
    <p class="article-meta">By Milwaukee Commercial Cleaning · Updated <time datetime="{a['date']}">{a['date']}</time></p>
{a['body']}
    <h2>Quick answers</h2>
    <div class="faq">{faqs_html}</div>
    <h2>More resources</h2>
    <div class="chips">{''.join(f'<a class="chip" href="/resources/{o["slug"]}">{o["title"].split(":")[0].split("?")[0]}</a>' for o in ARTICLES if o is not a)}<a class="chip" href="/commercial-cleaning-cost-milwaukee-wi">Cleaning cost guide</a><a class="chip" href="/resources/">All resources</a></div>
  </article>
</section>"""
        page = render(tpl, title=a["seo_title"], desc=a["desc"], url=url, main=main_html,
                      jsonld=ld(article, crumbs([("Home", DOMAIN + "/"), ("Resources", hub_url), (text(a["title"]), url)]), faq))
        (OUT / f"{a['slug']}.html").write_text(page)

    cards = "".join(f"""
      <div class="card"><div class="ic">📘</div><h3>{a['title']}</h3>
      <p>{a['summary']}</p>
      <a class="more" href="/resources/{a['slug']}">Read the guide →</a></div>""" for a in ARTICLES)
    cards += """
      <div class="card"><div class="ic">💲</div><h3>Commercial Cleaning Cost in Milwaukee</h3>
      <p>Typical per-square-foot and hourly rates, plus sample monthly budgets.</p>
      <a class="more" href="/commercial-cleaning-cost-milwaukee-wi">See pricing →</a></div>"""
    hub_main = f"""<section class="page-hero">
  <div class="container">
    <div class="crumbs"><a href="/">Home</a> / Resources</div>
    <h1>Commercial Cleaning Resources</h1>
    <p>Practical guides for Milwaukee office managers, practice managers and facility teams: how often to clean, what to put in a janitorial contract, and what it should cost.</p>
  </div>
</section>
<section class="section"><div class="container">
  <div class="grid grid-3">{cards}
  </div>
</div></section>"""
    hub = render(tpl, title="Commercial Cleaning Resources &amp; Guides | Milwaukee",
                 desc="Guides for Milwaukee facility and office managers: cleaning frequency, janitorial scope-of-work checklists and commercial cleaning costs.",
                 url=hub_url, main=hub_main,
                 jsonld=ld(crumbs([("Home", DOMAIN + "/"), ("Resources", hub_url)])))
    (OUT / "index.html").write_text(hub)

    sm = ROOT / "sitemap.xml"
    s = sm.read_text()
    for u in [hub_url] + [f"{DOMAIN}/resources/{a['slug']}" for a in ARTICLES]:
        if f"<loc>{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>{u}</loc><lastmod>{ARTICLES[0]['date']}</lastmod><priority>0.6</priority></url>\n</urlset>")
    sm.write_text(s)
    llms = ROOT / "llms.txt"
    t = llms.read_text()
    if "## Resources" not in t:
        t = t.rstrip() + "\n\n## Resources\n" + "".join(f"- {text(a['title'])}: {DOMAIN}/resources/{a['slug']}\n" for a in ARTICLES)
        llms.write_text(t)
    print(f"built resources hub + {len(ARTICLES)} articles")


if __name__ == "__main__":
    main()
