"""Run with python3 -B tests/test_local_services.py."""
import json
import re
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def page(service):
    return (ROOT / f"{service}-cleaning-milwaukee-wi.html").read_text(encoding="utf-8")


def schema(html, kind):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    return next(obj for obj in map(json.loads, blocks) if obj["@type"] == kind)


class LocalServices(unittest.TestCase):
    def test_local_snippets(self):
        for service, focus in [("office", "after-hours"), ("industrial", "warehouse")]:
            with self.subTest(service=service):
                html = page(service)
                title, = re.findall(r"<title>(.*?)</title>", html)
                desc, = re.findall(r'<meta name="description" content="([^"]+)">', html)
                self.assertLessEqual(len(unescape(title)), 60)
                self.assertLessEqual(len(unescape(desc)), 155)
                self.assertIn(f"{service} cleaning", title.lower())
                self.assertIn("Milwaukee", title)
                self.assertIn(focus, desc.lower())
                self.assertIn(f'property="og:title" content="{title}"', html)
                self.assertIn(f'property="og:description" content="{desc}"', html)
                self.assertEqual(schema(html, "Service")["description"], unescape(desc))


    def test_budget_link_in_service_copy(self):
        for service in ("office", "industrial"):
            with self.subTest(service=service):
                body = page(service).split('</header>')[1].split('id="quote"')[0]
                links = re.findall(r'<a href="/commercial-cleaning-cost-milwaukee-wi#calculator">([^<]+)</a>', body)
                self.assertTrue(any("calculator" in text.lower() for text in links))

    def test_office_schedule_for_hybrid_teams(self):
        body = page("office").split('<section class="page-hero">')[1].split('class="faq"')[0].lower()
        for term in ("commercial office cleaning", "after-hours office cleaning", "checklist",
                     "illustrative", "not past jobs", "third ward", "brookfield", "weekly"):
            self.assertTrue(term in body, term)
        self.assertIn('href="/areas-we-serve/brookfield-wi"', body)
        self.assertIn('href="/janitorial-services-milwaukee-wi"', body)

    def test_industrial_shift_plan_sets_boundaries(self):
        body = page("industrial").split('<section class="page-hero">')[1].split('class="faq"')[0].lower()
        for term in ("checklist", "illustrative", "not past jobs", "shift change", "forklift",
                     "production equipment", "active production", "oak creek", "menomonee valley"):
            self.assertTrue(term in body, term)
        self.assertIn('href="/areas-we-serve/oak-creek-wi"', body)
        self.assertIn('href="/floor-care-milwaukee-wi"', body)

    def test_scope_faq_matches_visible_answers(self):
        for service, topic in [("office", "shared hallways"), ("industrial", "square footage")]:
            with self.subTest(service=service):
                html = page(service)
                questions = schema(html, "FAQPage")["mainEntity"]
                visible = re.findall(r"<summary>(.*?)</summary>\s*<p>(.*?)</p>", html, re.S)
                self.assertTrue(any(topic in q.lower() for q, _ in visible))
                self.assertEqual([(q["name"], q["acceptedAnswer"]["text"]) for q in questions],
                                 [(unescape(q), unescape(a)) for q, a in visible])

if __name__ == "__main__":
    unittest.main()
