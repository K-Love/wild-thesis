"""Keep navigation available and consistent across every page family."""
import re
import unittest
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import build_headers

ROOT = Path(__file__).resolve().parents[1]

# Paths that 301 to a sitemap URL. Extensionless duplicates that already
# return 200 (for example /herb-directory.html) are not in this set.
REDIRECTING_SITEMAP_ALIASES = {
    '/herb-directory/',
    '/herb-explorer/',
    '/safety-notes/',
    '/safety-finder',
    '/safety-finder/',
    '/safety-finder.html',
}
CANONICALS = {
    'safety-notes.html': 'https://wildthesis.com/safety-notes',
    'privacy/index.html': 'https://wildthesis.com/privacy/',
    'terms/index.html': 'https://wildthesis.com/terms/',
}
HREF_RE = re.compile(r'''\bhref\s*=\s*(["'])(.*?)\1''', re.I | re.S)
REFRESH_RE = re.compile(r'''\bcontent\s*=\s*["']\s*0\s*;\s*url=([^"']+)["']''', re.I)
REPLACE_RE = re.compile(r'''location\.replace\(\s*(["'])(.*?)\1''')


class HeaderTests(unittest.TestCase):
    def test_all_headers_match_shared_source(self):
        self.assertEqual(build_headers.build(check=True), [])

    def test_every_header_loads_its_styles_and_interaction(self):
        pages = 0
        for path in ROOT.rglob('*.html'):
            if path == ROOT / 'components/site-header.html':
                continue
            html = path.read_text()
            if not build_headers.PATTERN.search(html):
                continue
            pages += 1
            with self.subTest(page=str(path.relative_to(ROOT))):
                self.assertEqual(html.count('href="/site-header.css"'), 1)
                self.assertEqual(html.count('src="/site-header.js"'), 1)
                self.assertIn('href="/" aria-label="Wild Thesis home"', html)
        self.assertGreater(pages, 70)

    def test_self_referencing_canonicals_for_safety_and_policies(self):
        for rel, href in CANONICALS.items():
            html = (ROOT / rel).read_text()
            with self.subTest(page=rel):
                tag = f'<link rel="canonical" href="{href}">'
                self.assertEqual(html.count(tag), 1)
                self.assertEqual(html.count('rel="canonical"'), 1)

    def test_shared_nav_uses_sitemap_paths(self):
        html = (ROOT / 'components/site-header.html').read_text()
        self.assertIn('href="/herb-directory" class="nav__link">Herb Directory', html)
        self.assertIn('href="/herb-explorer" class="nav__link">Herb Explorer', html)
        self.assertIn('href="/safety-notes" class="nav__link">Safety Notes', html)

    def test_internal_links_avoid_redirecting_sitemap_aliases(self):
        bad = []
        missing_conditions = []
        for path in ROOT.rglob('*.html'):
            html = path.read_text()
            base = 'https://wildthesis.com/' + path.relative_to(ROOT).as_posix()
            raw_urls = [match.group(2) for match in HREF_RE.finditer(html)]
            raw_urls += REFRESH_RE.findall(html)
            raw_urls += [match.group(2) for match in REPLACE_RE.finditer(html)]
            for raw in raw_urls:
                parts = urlsplit(urljoin(base, raw))
                if parts.netloc not in ('wildthesis.com', 'www.wildthesis.com'):
                    continue
                rel = str(path.relative_to(ROOT))
                if parts.path in REDIRECTING_SITEMAP_ALIASES:
                    bad.append((rel, raw))
                if parts.path in ('/conditions', '/conditions/'):
                    missing_conditions.append((rel, raw))
        self.assertEqual(bad, [])
        self.assertEqual(missing_conditions, [])
