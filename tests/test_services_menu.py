"""Exercise a real pointer path; locator.click() alone jumps over hover gaps."""
import os
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright


class ServicesMenu(unittest.TestCase):
    def test_services_links_reachable(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/brave-browser-stable')
            page = browser.new_page(viewport={'width': 1440, 'height': 900})
            url = os.environ.get('MENU_URL', (Path(__file__).resolve().parents[1] / 'index.html').as_uri())
            if url.startswith('file:'):
                page.route('https://**/*', lambda route: route.abort())
            page.goto(url, wait_until='domcontentloaded')
            page.evaluate('document.fonts.ready')
            page.evaluate('''() => {
                window.chosen = [];
                document.querySelector('.nav-menu').addEventListener('click', event => {
                    event.preventDefault();
                    window.chosen.push(event.target.closest('a').pathname);
                });
            }''')
            menu = page.locator('.nav-menu')
            links = menu.locator('a').all()
            self.assertTrue(links)
            for i, link in enumerate(links):
                page.locator('.nav-top').hover()
                box = link.bounding_box()
                self.assertIsNotNone(box)
                x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
                page.mouse.move(x, y, steps=30)
                self.assertTrue(menu.is_visible(), 'Services collapsed on the way to ' + link.text_content())
                page.mouse.click(x, y)
                self.assertEqual(page.evaluate('window.chosen'), [a.get_attribute('href') for a in links[:i + 1]])
                page.mouse.move(2, 500)
                self.assertFalse(menu.is_visible())
            browser.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
