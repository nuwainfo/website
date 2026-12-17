"""An approved production build advertises public routes and keeps previews isolated."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from nuwa_cms import SiteBuilder, Sitemap

from build_snapshot import SnapshotRenderer


class ProductionTest(TestCase):
    def testProductionBuildProvidesCanonicalDiscovery(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory(prefix='nuwa-production-') as directory:
            site = Path(directory) / 'site'
            SiteBuilder(site, SnapshotRenderer(root, production=True)).build()

            home = BeautifulSoup((site / 'zh-hant/index.html').read_text(encoding='utf-8'),
                                 'html.parser')
            self.assertEqual('https://www.nuwainfo.com/zh-hant/',
                             home.select_one('link[rel="canonical"]')['href'])

            for locale in ('en', 'zh-hans'):
                alternate = BeautifulSoup((site / locale / 'index.html').read_text(encoding='utf-8'),
                                          'html.parser')
                self.assertEqual('https://www.nuwainfo.com/zh-hant/',
                                 alternate.select_one('link[rel="canonical"]')['href'])
                self.assertIn('noindex', alternate.select_one('meta[name="robots"]')['content'])

            search = BeautifulSoup((site / 'zh-hant/blog/search/index.html').read_text(encoding='utf-8'),
                                   'html.parser')
            self.assertIn('noindex', search.select_one('meta[name="robots"]')['content'])

            sitemap = ElementTree.parse(site / 'sitemap.xml')
            locations = {entry.text for entry in sitemap.findall(f'.//{{{Sitemap.NAMESPACE}}}loc')}
            self.assertIn('https://www.nuwainfo.com/zh-hant/', locations)
            self.assertIn('https://www.nuwainfo.com/zh-hant/blog/', locations)
            self.assertNotIn('https://www.nuwainfo.com/zh-hant/blog/search/', locations)
            self.assertNotIn('https://www.nuwainfo.com/en/', locations)
            self.assertNotIn('https://www.nuwainfo.com/zh-hans/', locations)
            self.assertTrue(all(url.startswith('https://www.nuwainfo.com/') for url in locations))

            robots = (site / 'robots.txt').read_text(encoding='utf-8')
            self.assertIn('Sitemap: https://www.nuwainfo.com/sitemap.xml', robots)
            self.assertNotIn('Disallow: /', robots)
            self.assertNotIn('noindex', (site / '_headers').read_text(encoding='utf-8'))
            self.assertIn('https://www.nuwainfo.com/', (site / 'zh-hant/feed.xml').read_text(encoding='utf-8'))
