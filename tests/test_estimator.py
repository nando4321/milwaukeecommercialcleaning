"""Budget widget checks; no lead is sent. Run with Python + Playwright."""
import os
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SLUG = 'commercial-cleaning-cost-milwaukee-wi'


class EstimatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path='/usr/bin/brave-browser-stable', headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.p = self.browser.new_page(reduced_motion='reduce')
        self.addCleanup(self.p.close)
        self.p.set_default_timeout(3000)
        base = os.environ.get('ESTIMATOR_BASE', '')
        url = base + '/' + SLUG if base else (ROOT / (SLUG + '.html')).as_uri()
        self.p.route('**/*', lambda r: r.continue_() if r.request.url.startswith((base or 'file:') + '/') else r.abort())
        self.p.goto(url + '#calculator', wait_until='domcontentloaded')
        self.assertTrue(self.p.locator('#calculator').is_visible(), 'Calculator missing')

    def test_custom_and_medical(self):
        self.p.select_option('#budget-type', 'Medical / Dental')
        self.assertEqual(self.p.inner_text('#budget-visit'), '$350–$700')
        self.assertTrue(self.p.locator('#budget-recurring').is_hidden())
        self.p.select_option('#budget-type', 'Industrial / Warehouse')
        self.assertTrue(self.p.locator('#budget-numbers').is_hidden())
        self.assertIn('walkthrough', self.p.inner_text('#budget-note'))
        self.p.select_option('#budget-frequency', '3')
        self.p.click('#budget-use')
        for key, val in [('Building Type', 'Industrial / Warehouse'), ('Days Per Week', '3'), ('Square Feet', '2500')]:
            self.assertEqual(self.p.input_value(f'.quote-form [name="{key}"]'), val)
        self.assertFalse(self.p.is_checked('[name="Consent"]'))

    def test_invalid_area(self):
        for invalid in ['', '0', '-1', '1.2', '1,5', '1e3', '999999999999999999']:
            self.p.fill('#budget-area', invalid)
            self.assertTrue(self.p.locator('#budget-numbers').is_hidden())
            self.assertEqual(self.p.get_attribute('#budget-area', 'aria-invalid'), 'true')
        self.p.fill('#budget-area', '1,000')
        self.assertEqual(self.p.inner_text('#budget-visit'), '$80–$200')

    def test_mobile(self):
        self.p.set_viewport_size({'width': 360, 'height': 800})
        self.p.fill('#budget-area', '1000000')
        self.p.select_option('#budget-frequency', '7')
        self.assertTrue(self.p.eval_on_selector('#calculator', 'el=>el.scrollWidth<=el.clientWidth'))

    def test_area_pricing(self):
        self.p.fill('#budget-area', '2500')
        self.p.select_option('#budget-frequency', '2')
        self.assertEqual(self.p.inner_text('#budget-visit'), '$200–$500')
        self.assertEqual(self.p.inner_text('#budget-month'), '$1,733–$4,333')


if __name__ == '__main__':
    unittest.main(verbosity=2)
