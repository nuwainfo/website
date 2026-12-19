"""Faithfully publish the HTTrack rendering, preserving its DOM, CSS, artwork and copy."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

from nuwa_cms import Renderer, SiteBuilder

from BlogCatalog import BlogCatalog
from BlogDiscovery import BlogDiscovery
from BlogSearch import BlogSearch
from BlogSidebar import BlogSidebar
from FontAssets import FontAssets
from LegacyRoutes import LegacyRoutes
from LicensedAssets import LicensedAssets
from LocalePages import LocalePages, PageNavigation
from NuwaArticleCatalog import NuwaArticleCatalog
from ProductionMetadata import ProductionMetadata
from PublicAnalytics import PublicAnalytics
from PublicPolicy import PublicPolicy
from PublicSite import PublicSite
from SiteConfig import NuwaSiteConfig
from SitePublishing import SitePublishing
from SnapshotArchive import SnapshotArchive
from SocialLinks import SocialLinks
from markdown_overlay import MarkdownOverlay

ROOT = Path(__file__).resolve().parent


class SnapshotRenderer(Renderer):
    _STATIC_URL_PATTERNS = (
        (re.compile(r'(?P<q>["\'])(?:\.\./)+static/'), r'\g<q>/static/'),
        (re.compile(r'(?P<q>["\'])(?:\.\./)+media/'), r'\g<q>/media/'),
        (re.compile(r'(?P<q>["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/'), r'\g<q>/\2/'),
    )
    _REQUIRED_STYLESHEETS = (
        'css/vendors/Bootstrap/bootstrap.min.css',
        'css/plugins/navigation.min.css',
        'css/main.css',
        'css/theme-font.min.css',
        'css/MyStyle.css',
    )

    @staticmethod
    def _disableObsoleteCMSAssetRewriter(site: Path):
        script = site / 'static/js/FixTemplate.js'
        if not script.is_file():
            raise FileNotFoundError(f'Expected legacy workaround script: {script}')

        source = script.read_text(encoding='utf-8')
        marker = '// Fix template use js to render link #2982.'
        unsafe = "var allLink = $j('link, script').each"
        if source.count(marker) != 1 or source.count(unsafe) != 1:
            raise ValueError('Legacy FixTemplate.js has changed; inspect it before publishing')

        safe = source[:source.index(marker)].rstrip()
        safe += '\n\n// Static-site migration: removed CMS-only asset-link rewriting (#2982).\n'
        script.write_text(safe, encoding='utf-8')
        if unsafe in script.read_text(encoding='utf-8'):
            raise AssertionError('CMS asset URL mutation is still present')

        print('Disabled obsolete Django-CMS CSS/JS URL mutation (FixTemplate.js)')

    @classmethod
    def _normalizeStaticURLs(cls, site: Path):
        stylesheet = site / 'static/css/MyStyle.css'
        version = hashlib.sha256(stylesheet.read_bytes()).hexdigest()[:12]
        checked = 0

        for page in site.rglob('*.html'):
            if not page.is_file():
                continue

            body = page.read_text(encoding='utf-8', errors='replace')
            updated = body
            for pattern, replacement in cls._STATIC_URL_PATTERNS:
                updated = pattern.sub(replacement, updated)
            updated = re.sub(r'(/static/css/MyStyle\.css)(?=["\'])', rf'\1?v={version}', updated)
            if updated != body:
                page.write_text(updated, encoding='utf-8')
            checked += 1

        missing = [path for path in cls._REQUIRED_STYLESHEETS if not (site / 'static' / path).is_file()]
        if missing:
            raise AssertionError('Required licensed stylesheets missing: ' + ', '.join(missing))

        home = (site / 'zh-hant' / 'index.html').read_text(encoding='utf8')
        for path in cls._REQUIRED_STYLESHEETS:
            if '/static/' + path not in home:
                raise AssertionError('Wrong stylesheet URL /static/' + path)

        print(f'Normalized asset URLs on {checked} HTML documents; required stylesheets verified')

    def __init__(self, root: Path, *, production=False):
        self.root = root
        self.production = production

    def prepare(self):
        NuwaArticleCatalog.validateSources(self.root, NuwaSiteConfig(self.root).locales)
        LicensedAssets(self.root).ensure()

    def render(self, output):
        site = output.directory
        static = self.root / 'static'
        if static.exists():
            output.copyAssets(static, Path('static'))

        archive = SnapshotArchive(self.root)
        pages = archive.extract(site, 'html')
        assets = archive.extract(site, 'assets')
        output.copyAssets(self.root / 'content/assets', Path('assets'))

        stylesheet = site / 'static/css/MyStyle.css'
        with stylesheet.open('a', encoding='utf-8') as stream:
            stream.write('\n' + (self.root / 'templates/blog-articles.css').read_text(encoding='utf-8'))

        config = NuwaSiteConfig(self.root)
        self.routes = LegacyRoutes(site, config, PublicPolicy(self.root))
        self.routes.collect()

        overlay = MarkdownOverlay(self.root, site)
        overlay.applyLegacy()

        self._normalizeStaticURLs(site)
        self._disableObsoleteCMSAssetRewriter(site)
        FontAssets(self.root, site).apply()

        publicSite = PublicSite(site, self.routes)
        publicSite.apply()

        self.localePages = LocalePages(self.root, site, self.routes)
        self.localePages.copyBaseline()

        overlay.captureArticleTemplate()
        self.blogCatalog = BlogCatalog(self.root, site, self.routes)
        freshCount = overlay.applyFreshPosts(self.blogCatalog)
        print(f'Markdown overlays: {freshCount} new locale posts')

        freshPages = (site / locale.prefix / entry.article.route / 'index.html'
                      for locale in config.locales.values()
                      for entry in self.blogCatalog.forLocale(locale.key).entries if not entry.historical)
        publicSite.apply(freshPages)

        navigation = PageNavigation(
            site, self.routes, BlogSidebar(site, self.blogCatalog),
            SocialLinks(self.blogCatalog, self.routes),
            plannedRoutes=BlogDiscovery.plannedRoutesFor(self.blogCatalog),
        )
        discovery = BlogDiscovery(site, self.blogCatalog, self.routes, overlay, navigation)
        discovery.buildListings()
        BlogSearch(self.root, site, config, self.blogCatalog).build()
        discovery.buildNeighbors()
        self.localePages.applyNavigation(navigation, skipPaths=discovery.finalizedPaths)

        home = site / 'zh-hant' / 'index.html'
        if not home.is_file():
            raise AssertionError('Missing original Traditional Chinese homepage')

        articleCount = len(list((site / 'zh-hant' / 'blog').rglob('index.html')))
        print(f'HTTrack snapshot ready: {pages} HTML, {assets} assets, {articleCount} blog-related routes')

    def publishMetadata(self, output):
        SitePublishing(self.root, output.directory, self.blogCatalog, preview=not self.production).writeFeeds()
        if self.production:
            analytics = PublicAnalytics(self.root, self.routes.config)
            ProductionMetadata(output.directory, self.routes, self.blogCatalog,
                               self.localePages.fallbackPaths, analytics).write()

    def writeHostingFiles(self, output):
        site = output.directory

        # Avoid Cloudflare Pages SPA fallback serving HTTP 200 HTML for missing assets.
        (site / '404.html').write_text(
            '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
            '<meta name="robots" content="noindex"><title>404 | Nuwa</title></head>'
            '<body><h1>404 - Page not found</h1><p><a href="/zh-hant/">Home</a></p></body></html>\n',
            encoding='utf-8',
        )

        robots = 'User-agent: *\nDisallow: /\n'
        headers = '/*\n  X-Robots-Tag: noindex, nofollow\n'
        if self.production:
            config = NuwaSiteConfig(self.root)
            robots = f'User-agent: *\nAllow: /\nSitemap: {config.siteURL}sitemap.xml\n'
            headers = '/*\n  X-Content-Type-Options: nosniff\n'

        (site / 'robots.txt').write_text(robots, encoding='utf8')
        (site / '_headers').write_text(headers, encoding='utf8')
        (site / '_redirects').write_text('# Legacy public routes are handled by the Pages worker.\n', encoding='utf8')
        self.routes.writeWorker(self.root, production=self.production)


def build(*, production=False):
    site = SiteBuilder(ROOT / 'site', SnapshotRenderer(ROOT, production=production)).build()
    print('Site output:', site)


if __name__ == '__main__':
    build()
