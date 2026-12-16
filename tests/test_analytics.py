"""Google Analytics 4 tag on every page, plus lead and call events (Local SEO playbook Part 14)."""
import functools
import http.server
import os
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("GA_BASE")
GA_ID = "G-05ZN7TS1VY"


def html_pages():
    return [p for p in sorted(ROOT.rglob("*.html")) if not ({"tests", ".git"} & set(p.parts))]


class StaticChecks(unittest.TestCase):
    def test_every_page_has_one_ga4_tag_in_head(self):
        pages = html_pages()
        self.assertGreaterEqual(len(pages), 30)
        for page in pages:
            html = page.read_text()
            with self.subTest(page=str(page.relative_to(ROOT))):
                head = html.split("</head>", 1)[0]
                self.assertEqual(html.count("googletagmanager.com/gtag/js?id=%s" % GA_ID), 1)
                self.assertIn("gtag('config', '%s')" % GA_ID, head)
                self.assertLess(head.index('charset="utf-8"'), head.index("gtag/js"))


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

    def open(self, width=1366):
        page = self.browser.new_page(viewport={"width": width, "height": 900})
        # Never send test hits to the real property.
        page.route("**/www.googletagmanager.com/**", lambda r: r.fulfill(status=200, body=""))
        page.route("**/*google-analytics.com/**", lambda r: r.fulfill(status=204, body=""))
        page.goto(self.base + ("/" if BASE else "/index.html"))
        return page

    def events(self, page):
        return page.evaluate("(window.dataLayer||[]).filter(a=>a[0]==='event').map(a=>[a[1],a[2]||{}])")

    def test_quote_success_sends_generate_lead(self):
        page = self.open()
        page.route("https://api.web3forms.com/submit",
                   lambda r: r.fulfill(status=200, content_type="application/json", body='{"success": true}'))
        page.route("**/thank-you", lambda r: r.fulfill(status=200, body="ok"))
        form = page.locator(".quote-form").first
        form.locator('[name="Business Name"]').fill("TEST")
        form.locator('[name="First Name"]').fill("Test")
        form.locator('[name="Last Name"]').fill("Lead")
        form.locator('[name="email"]').fill("test@example.com")
        form.locator('[name="Phone"]').fill("4145550100")
        form.locator('[name="Found Us Via"]').select_option("Google Maps")
        form.locator('[name="Consent"]').check()
        with page.expect_navigation(url="**/thank-you"):
            form.locator('button[type="submit"]').click()
        # dataLayer is gone after navigation, so the page mirrors events into sessionStorage for testing.
        sent = page.evaluate("JSON.parse(sessionStorage.getItem('mccLastLeadEvent')||'null')")
        self.assertEqual(sent["name"], "generate_lead")
        self.assertEqual(sent["params"]["lead_source"], "Google Maps")
        self.assertNotIn("test@example.com", str(sent))
        page.close()

    def test_failed_quote_sends_no_lead(self):
        page = self.open()
        page.route("https://api.web3forms.com/submit", lambda r: r.fulfill(status=500, body="no"))
        form = page.locator(".quote-form").first
        for name, value in [("Business Name", "TEST"), ("First Name", "T"), ("Last Name", "L"),
                            ("email", "t@example.com"), ("Phone", "4145550100")]:
            form.locator('[name="%s"]' % name).fill(value)
        form.locator('[name="Consent"]').check()
        form.locator('button[type="submit"]').click()
        page.wait_for_timeout(800)
        self.assertNotIn("generate_lead", [e[0] for e in self.events(page)])
        page.close()

    def test_phone_tap_sends_click_to_call(self):
        page = self.open(390)
        page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a[href^=\"tel:\"]')) e.preventDefault(); })")
        page.locator(".mobile-call").click()
        names = [e for e in self.events(page) if e[0] == "click_to_call"]
        self.assertEqual(len(names), 1)
        self.assertEqual(names[0][1]["link_location"], "mobile_call_bar")
        page.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
