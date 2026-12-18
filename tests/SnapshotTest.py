"""Check essential reader-facing output from the normal preview build."""

from pathlib import Path
from unittest import TestCase
from urllib.parse import urlsplit

from bs4 import BeautifulSoup


class SnapshotTest(TestCase):
    site = Path(__file__).resolve().parents[1] / 'site'

    def testReaderCanOpenSiteAndLoadStylesheets(self):
        for route in ('index.html', 'zh-hant/index.html', 'zh-hant/about_us/index.html',
                      'zh-hant/service/index.html', 'zh-hant/blog/index.html'):
            self.assertTrue((self.site / route).is_file(), route)

        home = BeautifulSoup((self.site / 'zh-hant/index.html').read_text(encoding='utf-8'),
                             'html.parser')
        stylesheets = home.select('link[rel="stylesheet"][href^="/static/"]')
        self.assertTrue(stylesheets, 'The homepage must load local stylesheets')
        for stylesheet in stylesheets:
            path = urlsplit(stylesheet['href']).path.lstrip('/')
            self.assertTrue((self.site / path).is_file(), stylesheet['href'])

    def testPreviewAndMissingPagesAreNotIndexed(self):
        self.assertIn('noindex', (self.site / '_headers').read_text(encoding='utf-8'))
        missing = (self.site / '404.html').read_text(encoding='utf-8')
        self.assertIn('404', missing)
        self.assertIn('noindex', missing)

    def testRetiredShopIsNotPublished(self):
        for prefix in ('', 'zh', 'zh-hant', 'zh-hans', 'en'):
            self.assertFalse((self.site / prefix / 'shop').exists())
