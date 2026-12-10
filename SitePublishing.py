"""Publish fresh Markdown feeds without changing the archived website body."""

from pathlib import Path
import re

from bs4 import BeautifulSoup
from nuwa_cms import ArticleCatalog, PageSEO, SiteFeeds

from SiteConfig import NuwaSiteConfig


class SitePublishing:
    _HEAD = re.compile(r'(<head\b[^>]*>)(.*?)(</head\s*>)', re.I | re.S)

    def __init__(self, root: Path, site: Path):
        self.root = root
        self.site = site
        self.config = NuwaSiteConfig(root, preview=True)
        self.seo = PageSEO(self.config)

    def _catalog(self, localeKey):
        directory = self.root / 'content' / localeKey / 'blog' / 'posts'
        return ArticleCatalog(directory, recursive=False)

    def writeFeeds(self):
        SiteFeeds(self.config, self._catalog).write(self.site)

        for locale in self.config.locales.values():
            listing = self.site / locale.prefix / 'blog' / 'index.html'
            if listing.is_file():
                self._writeDiscovery(listing, locale)

            for article in self._catalog(locale.key).visibleArticles():
                page = self.site / locale.prefix / article.route / 'index.html'
                self._writeDiscovery(page, locale)

    def _writeDiscovery(self, page, locale):
        html = page.read_text(encoding='utf-8')
        match = self._HEAD.search(html)
        if not match:
            raise ValueError(f'Missing HTML head: {page}')

        head = BeautifulSoup(match.group(2), 'html.parser')
        for link in head.select('link[type="application/rss+xml"]'):
            link.decompose()

        discovery = self.seo.feedDiscovery(locale)
        updated = html[:match.start(2)] + str(head) + '\n' + discovery + '\n' + html[match.end(2):]
        page.write_text(updated, encoding='utf-8')
