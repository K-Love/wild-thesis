import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
import build_discovery

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.urls = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('class') == 'herb-card':
            self.urls.append(attrs['href'])

class DiscoveryTests(unittest.TestCase):
    def test_generated_files_are_reproducible(self):
        paths = [Path(p) for p in ['herb-directory.html', 'herb-directory/index.html', 'herb-search-index.js']]
        before = [p.read_bytes() for p in paths]
        build_discovery.build()
        self.assertEqual(before, [p.read_bytes() for p in paths])

    def test_both_directories_match_catalogue(self):
        expected = [h['url'] for h in build_discovery.catalogue()]
        for p in ['herb-directory.html', 'herb-directory/index.html']:
            links = Links(); links.feed(Path(p).read_text())
            self.assertEqual(links.urls, expected)

    def test_card_fields_are_escaped(self):
        html = build_discovery.render_cards([dict(url='/herbs/test', name='<img onerror="x">', scientific='A & B')])
        self.assertNotIn('<img', html)
        self.assertIn('A &amp; B', html)
        self.assertIn('&quot;', html)

    def test_discovery_urls_use_html_canonical(self):
        for herb in build_discovery.catalogue():
            self.assertTrue(herb['url'].endswith('.html'), herb['id'])
            self.assertTrue((build_discovery.ROOT / herb['url'].lstrip('/')).is_file(), herb['url'])

    def test_concern_links_match_sitemap(self):
        sitemap = (build_discovery.ROOT / 'sitemap.xml').read_text()
        expected = re.findall(r'https://wildthesis.com(/conditions/[a-z0-9-]+\.html)', sitemap)
        self.assertEqual(len(expected), 15)
        self.assertEqual(len(set(expected)), 15)
        for rel in ('index.html', 'herb-explorer.html', 'herb-explorer/index.html'):
            html = (build_discovery.ROOT / rel).read_text()
            hrefs = re.findall(r'href="(/conditions/[^"]*)"', html)
            self.assertEqual(hrefs, expected, rel)
            for href in hrefs:
                self.assertTrue((build_discovery.ROOT / href.lstrip('/')).is_file(), href)

    def test_published_pages_do_not_link_extensionless_profiles(self):
        bare = re.compile(r'''["']((?:\.\./|/)?herbs/[a-z0-9-]+)(?=["'#?])''')
        found = []
        root = build_discovery.ROOT
        for path in list(root.rglob('*.html')) + list(root.rglob('*.js')):
            if 'tests' in path.parts:
                continue
            text = path.read_text(encoding='utf-8')
            for match in bare.finditer(text):
                found.append((str(path.relative_to(root)), match.group(1)))
        self.assertEqual(found, [])

if __name__ == '__main__': unittest.main()
