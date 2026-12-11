# Milwaukee Commercial Cleaning — Static Website

Static HTML site for **commercialcleaningmilwaukee.com**. No build step, no dependencies.

## Pages (20 total)
- `index.html` — homepage
- 5 service pages + `commercial-cleaning-cost-milwaukee-wi.html` (pricing guide)
- `areas-we-serve/` — hub + Milwaukee, Greenfield, Franklin, Oak Creek, New Berlin, Waukesha
- `industries-we-serve/` — hub + Offices/Corporate, Medical/Dental, Industrial/Warehouse, Retail/Gyms/Schools
- `thank-you.html` (noindex), plus `sitemap.xml`, `robots.txt`, `llms.txt`

## ⚠️ Confirm before launch
- **Phone:** `(262) 216-2462` — live across the site; confirm it's correct.
- **Email:** `fernando@commercialcleaningmilwaukee.com` — placeholder; confirm/create this mailbox.
- **Form recipient:** quote forms currently send to `fernandojr@waukeshacleaningpros.com` — update when your business mailbox is ready.

## Quote forms
All 19 quote forms use Web3Forms and deliver to `fernandojr@waukeshacleaningpros.com`.
The access key in the HTML is a public, client-side form identifier, not a secret.
Keep recipient settings in the Web3Forms dashboard in sync when changing mailboxes.

With JavaScript enabled, the form redirects to `/thank-you.html` only after the
API confirms success. Service errors, rejected submissions, and connection
failures preserve the customer's entries and show an inline retry/call message.
Without JavaScript, the HTML form posts directly to Web3Forms with a success redirect.

Regression tests require Python, Playwright, and a Chromium-compatible browser:
`python tests/test_quote_forms.py`. The browser executable is currently configured
for Brave at `/usr/bin/brave-browser-stable`; adjust that path for other systems.
Tests intercept provider requests and do not send customer emails.

## Branding (installed)
Real brand assets are wired in: navy serif wordmark (`assets/logo-header.png` in the
header, `assets/logo-white-gold.png` in the footer), full favicon set + `site.webmanifest`,
and `assets/og-image.jpg` for social sharing. Brand colors: navy `#052640`, gold `#be9045`,
cream `#fbf6f2`. Headings use Fraunces (to match the wordmark); body uses Manrope.

Photos live in `assets/img/` (hero, team, van, conference). Google review link and the
Trustmary reviews widget are already configured.

## Deploy (Cloudflare Pages)
1. Push this folder to a GitHub repo.
2. Cloudflare Pages → Create project → connect the repo.
3. Build command: *(none)* · Output directory: `/` (root).
4. Add custom domain `commercialcleaningmilwaukee.com`.

## SEO notes
- Each city/industry page has unique copy + `Service` + `BreadcrumbList` JSON-LD.
- Pricing guide uses `FAQPage` schema; homepage uses `CleaningService`.
- Update `sitemap.xml`, `robots.txt`, and `llms.txt` if you add/remove pages.
