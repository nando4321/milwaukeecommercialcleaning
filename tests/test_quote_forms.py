"""Regression checks for quote delivery. Run with Python + Playwright installed."""
import functools
import http.server
import json
from pathlib import Path
import threading
import unittest
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
KEY = "02b6b116-8e75-4f45-ba34-20868e14d7ee"
ENDPOINT = "https://api.web3forms.com/submit"


class Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.current = {"attrs": attrs, "inputs": {}}
            self.forms.append(self.current)
        elif tag == "input" and self.current is not None:
            self.current["inputs"][attrs.get("name")] = attrs

    def handle_endtag(self, tag):
        if tag == "form":
            self.current = None


def quote_pages():
    pages = []
    for path in sorted(ROOT.rglob("*.html")):
        parser = Forms()
        parser.feed(path.read_text())
        for form in parser.forms:
            if "quote-form" in form["attrs"].get("class", ""):
                pages.append((path.relative_to(ROOT).as_posix(), form))
    return pages


class QuoteMarkupTests(unittest.TestCase):
    def test_every_quote_form_has_native_web3forms_fallback(self):
        pages = quote_pages()
        self.assertTrue(pages, "No quote forms found")
        for path, form in pages:
            with self.subTest(page=path):
                self.assertEqual(form["attrs"].get("action"), ENDPOINT)
                self.assertEqual(form["attrs"].get("method", "").upper(), "POST")
                fields = form["inputs"]
                self.assertEqual(fields["access_key"]["value"], KEY)
                self.assertEqual(fields["email"]["type"], "email")
                self.assertIn("required", fields["email"])
                self.assertEqual(fields["redirect"]["value"], "https://commercialcleaningmilwaukee.com/thank-you.html")
                self.assertIn("subject", fields)
                self.assertIn("botcheck", fields)
                self.assertFalse(any(name.startswith("_") for name in fields if name))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class QuoteBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path="/usr/bin/brave-browser-stable", headless=True, args=["--no-sandbox"])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.context = self.browser.new_context(reduced_motion="reduce")
        self.context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(self.base) else route.abort())
        self.page = self.context.new_page()
        self.requests = []

    def tearDown(self):
        self.context.close()

    def fill(self, path="index.html"):
        self.page.goto(f"{self.base}/{path}#quote")
        self.page.locator('[name="Business Name"]').fill("REGRESSION TEST — not a customer")
        self.page.locator('[name="First Name"]').fill("Form")
        self.page.locator('[name="Last Name"]').fill("Test")
        self.page.locator('input[type="email"]').fill("diagnostic@example.com")
        self.page.locator('[name="Phone"]').fill("262-555-0100")
        self.page.locator('[name="Consent"]').check()

    def response(self, status=200, body=None):
        def respond(route):
            self.requests.append(route.request.post_data_json)
            route.fulfill(status=status, content_type="application/json", body=json.dumps(body if body is not None else {"success": True}))
        self.context.route(ENDPOINT, respond)

    def submit(self):
        self.page.locator('button[type="submit"]').click()

    def test_provider_500_preserves_details_and_stays_on_site(self):
        self.response(500, {"success": False, "message": "server error"})
        self.fill()
        original = self.page.url
        self.submit()
        from playwright.sync_api import expect
        expect(self.page.locator('[role="status"]')).to_contain_text("could not")
        self.assertEqual(self.page.url, original)
        self.assertEqual(self.page.locator('[name="Business Name"]').input_value(), "REGRESSION TEST — not a customer")
        expect(self.page.locator('button[type="submit"]')).to_be_enabled()

    def test_success_redirects_only_after_provider_acceptance(self):
        self.response()
        self.fill("areas-we-serve/new-berlin-wi.html")
        self.assertEqual(self.page.locator('[name="City"]').input_value(), "New Berlin")
        self.submit()
        self.page.wait_for_url("**/thank-you.html")
        self.assertTrue(self.page.url.startswith(self.base))
        self.assertEqual(len(self.requests), 1)
        payload = self.requests[0]
        self.assertEqual(payload["access_key"], KEY)
        self.assertEqual(payload["email"], "diagnostic@example.com")
        self.assertEqual(payload["Consent"], "on")
        self.assertNotIn("redirect", payload)

    def test_success_false_is_not_treated_as_delivered(self):
        self.response(200, {"success": False, "message": "Rejected"})
        self.fill()
        self.submit()
        from playwright.sync_api import expect
        expect(self.page.locator('[role="status"]')).to_contain_text("could not")
        self.assertNotIn("thank-you", self.page.url)

    def test_network_failure_preserves_details(self):
        self.context.route(ENDPOINT, lambda route: route.abort())
        self.fill()
        self.submit()
        from playwright.sync_api import expect
        expect(self.page.locator('[role="status"]')).to_contain_text("could not")
        expect(self.page.locator('button[type="submit"]')).to_be_enabled()
        self.assertEqual(self.page.locator('input[type="email"]').input_value(), "diagnostic@example.com")

    def test_malformed_provider_response_is_not_success(self):
        self.context.route(ENDPOINT, lambda route: route.fulfill(status=200, content_type="text/html", body="<h1>500 Server Error</h1>"))
        self.fill()
        self.submit()
        from playwright.sync_api import expect
        expect(self.page.locator('[role="status"]')).to_contain_text("could not")
        self.assertNotIn("thank-you", self.page.url)

    def test_required_fields_block_submission(self):
        self.response()
        self.page.goto(f"{self.base}/index.html#quote")
        self.submit()
        self.assertEqual(self.requests, [])
        self.assertFalse(self.page.locator("form").evaluate("f => f.checkValidity()"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
