"""Lead-source question, mobile call bar and short review link (Local SEO playbook Parts 6, 8, 14)."""
import functools
import http.server
import os
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("LEAD_BASE")
REVIEW_URL = "https://g.page/r/CUCe5wVuSk1OEBM/review"
SOURCE_OPTIONS = [
    "Google Maps", "Google search", "ChatGPT or another AI assistant", "Bing",
    "Yelp or another directory", "Facebook or LinkedIn", "Referral",
    "Chamber of Commerce", "Other",
]


def form_pages():
    pages = [p for p in sorted(ROOT.rglob("*.html")) if "tests" not in p.parts]
    return [p for p in pages if 'class="quote-form"' in p.read_text()]


class StaticChecks(unittest.TestCase):
    def test_every_quote_form_asks_how_they_found_us(self):
        pages = form_pages()
        self.assertGreaterEqual(len(pages), 28)
        for page in pages:
            html = page.read_text()
            with self.subTest(page=str(page.relative_to(ROOT))):
                self.assertEqual(html.count('name="Found Us Via"'), html.count('class="quote-form"'))
                for option in SOURCE_OPTIONS:
                    self.assertIn("<option>%s</option>" % option, html)
                # optional: must never block a quote
                start = html.index('name="Found Us Via"')
                self.assertNotIn("required", html[start - 40:start + 60])

    def test_review_shortlink(self):
        lines = (ROOT / "_redirects").read_text().splitlines()
        self.assertIn("/review %s 302" % REVIEW_URL, lines)


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if BASE:
            cls.base = BASE.rstrip("/")
        else:
            handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
            handler.log_message = lambda *a: None
            cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
            threading.Thread(target=cls.server.serve_forever, daemon=True).start()
            cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path="/usr/bin/brave-browser-stable")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        if not BASE:
            cls.server.shutdown()

    def page(self, width, height, path="/"):
        page = self.browser.new_page(viewport={"width": width, "height": height})
        url = self.base + path
        if not BASE and path.endswith("/"):
            url += "index.html"
        page.goto(url)
        return page

    def test_mobile_call_bar_stays_on_screen(self):
        page = self.page(390, 840)
        bar = page.locator(".mobile-call")
        self.assertTrue(bar.is_visible())
        top = page.locator(".topbar-phone").get_attribute("href")
        self.assertEqual(bar.get_attribute("href"), top)
        page.mouse.wheel(0, 4000)
        page.wait_for_timeout(300)
        box = bar.bounding_box()
        self.assertTrue(bar.is_visible())
        self.assertLessEqual(box["y"] + box["height"], 840)
        page.close()

    def test_call_bar_hidden_on_desktop(self):
        page = self.page(1366, 900)
        self.assertFalse(page.locator(".mobile-call").is_visible())
        page.close()

    def test_source_reaches_payload(self):
        page = self.page(1366, 900)
        captured = {}

        def handle(route):
            captured["body"] = route.request.post_data_json
            route.fulfill(status=200, content_type="application/json", body='{"success": true}')

        page.route("https://api.web3forms.com/submit", handle)
        page.route("**/thank-you", lambda r: r.fulfill(status=200, body="ok"))
        form = page.locator(".quote-form").first
        form.locator('[name="Business Name"]').fill("TEST")
        form.locator('[name="First Name"]').fill("Test")
        form.locator('[name="Last Name"]').fill("Lead")
        form.locator('[name="email"]').fill("test@example.com")
        form.locator('[name="Phone"]').fill("4145550100")
        form.locator('[name="Found Us Via"]').select_option("ChatGPT or another AI assistant")
        form.locator('[name="Consent"]').check()
        form.locator('button[type="submit"]').click()
        page.wait_for_timeout(800)
        self.assertEqual(captured["body"]["Found Us Via"], "ChatGPT or another AI assistant")
        page.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
