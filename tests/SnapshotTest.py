"""Check essential reader-facing output from the normal preview build."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from unittest import TestCase
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from nuwa_cms import MarkdownDocument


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

    def testHistoricalArticlesPresentTheirOwnTitleAndSummary(self):
        archive = self.site.parent / 'content/zh-hant/blog/archive'
        for source in sorted(archive.glob('*.md')):
            metadata = MarkdownDocument.read(source).metadata
            page = self.site / 'zh-hant/blog' / metadata['slug'] / 'index.html'
            document = BeautifulSoup(page.read_text(encoding='utf-8'), 'lxml')

            with self.subTest(source=source.name):
                title = metadata['title'].strip()
                self.assertEqual(f'{title} | Nuwa Information', document.title.text)
                self.assertEqual(title, document.select_one('h1.page-title').text)

                description = ' '.join((metadata.get('description') or '').split())
                self.assertEqual(description, document.select_one('meta[name="description"]')['content'])

    def testBlogPagesDoNotShowTemplatePlaceholders(self):
        placeholders = ('Typography', 'Lorem ipsum', '8 800 567.890.11', 'info@topten.com',
                        'Melbourne, Australia', '795 South Park Avenue')
        for page in (self.site / 'zh-hant/blog').rglob('*.html'):
            if not page.is_file():
                continue

            html = page.read_text(encoding='utf-8')
            for placeholder in placeholders:
                self.assertNotIn(placeholder, html, page)

    def testRetiredShopIsNotPublished(self):
        for prefix in ('', 'zh', 'zh-hant', 'zh-hans', 'en'):
            self.assertFalse((self.site / prefix / 'shop').exists())

    def testBlogReadersSeeCurrentContactAndOnlyNamedTags(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            folder = self.site / locale / 'blog'
            for page in folder.rglob('*.html'):
                html = page.read_text(encoding='utf-8')
                self.assertNotIn('/blog/tag//', html, page)
                self.assertNotIn('qtx1383c', html, page)

            home = BeautifulSoup((folder / 'index.html').read_text(encoding='utf-8'), 'lxml')
            headerContact = home.select_one('a[data-nav-label="contact-line"]')
            sidebarContact = home.select_one('.follow-wrap a[href]')
            self.assertIsNotNone(sidebarContact, locale)
            self.assertEqual(headerContact['href'], sidebarContact['href'], locale)

            for tag in home.select('a[href*="/blog/tag/"]'):
                self.assertTrue(tag.get_text(strip=True), tag)

    def testReadersSeeCurrentCopyrightYear(self):
        year = datetime.now(ZoneInfo('Asia/Taipei')).year
        for locale in ('zh-hant', 'en', 'zh-hans'):
            for route in ('index.html', 'about_us/index.html', 'blog/index.html'):
                with self.subTest(locale=locale, route=route):
                    page = self.site / locale / route
                    html = BeautifulSoup(page.read_text(encoding='utf-8'), 'lxml')
                    self.assertIn(f'© {year}', html.select_one('#site-footer .sub-footer').get_text())
