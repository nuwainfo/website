"""Faithfully publish the HTTrack rendering, preserving its DOM, CSS, artwork and copy.

This baseline deliberately does NOT transform the old website into Markdown.
The HTML snapshots are the visual acceptance baseline. Markdown overlays can be
introduced one page at a time *after* the baseline is approved.
"""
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
from LocalePages import LocalePages
from PublicAnalytics import PublicAnalytics
from PublicSite import PublicSite
from PublicPolicy import PublicPolicy
from ProductionMetadata import ProductionMetadata
from LicensedAssets import LicensedAssets
from NuwaArticleCatalog import NuwaArticleCatalog
from SiteConfig import NuwaSiteConfig
from SitePublishing import SitePublishing
from SocialLinks import SocialLinks
from SnapshotArchive import SnapshotArchive
from markdown_overlay import MarkdownOverlay
from strip_blog_engagement import remove_engagement

ROOT = Path(__file__).resolve().parent


def normalize_static_urls(site: Path):
    """Use absolute local asset URLs across all snapshot path depths.

    HTTrack generated ../static and ../../static links relative to each crawled
    URL. A CDN's slash-canonicalization can otherwise break every stylesheet.
    """
    expressions=[
        (re.compile(r'(?P<q>["\'])(?:\.\./)+static/'),r'\g<q>/static/'),
        (re.compile(r'(?P<q>["\'])(?:\.\./)+media/'),r'\g<q>/media/'),
        (re.compile(r'(?P<q>["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/'),r'\g<q>/\2/'),
    ]
    checked=0
    stylesheet = site / 'static/css/MyStyle.css'
    version = hashlib.sha256(stylesheet.read_bytes()).hexdigest()[:12]

    for page in site.rglob('*.html'):
        if not page.is_file():continue
        body=page.read_text(encoding='utf-8',errors='replace')
        new=body
        for pat,repl in expressions:new=pat.sub(repl,new)
        new = re.sub(r'(/static/css/MyStyle\.css)(?=["\'])', rf'\1?v={version}', new)
        if new!=body:page.write_text(new,encoding='utf-8')
        checked+=1

    required=('css/vendors/Bootstrap/bootstrap.min.css','css/plugins/navigation.min.css','css/main.css','css/theme-font.min.css','css/MyStyle.css')
    missing=[p for p in required if not (site/'static'/p).is_file()]
    if missing:raise AssertionError('Required licensed stylesheets missing: '+', '.join(missing))

    home=(site/'zh-hant'/'index.html').read_text(encoding='utf8')
    for p in required:
        if '/static/'+p not in home:raise AssertionError('Wrong stylesheet URL /static/'+p)
    print(f'Normalized asset URLs on {checked} HTML documents; required stylesheets verified')

def disable_obsolete_cms_asset_rewriter(site: Path):
    """Disable the old Django-CMS workaround that dynamically changes CSS/JS URLs.

    The static snapshot has already normalized all CSS/JS links to /static/.
    FixTemplate.js still tries to prefix them with CMS_STATIC (an HTTrack
    /static/index.html placeholder). On Cloudflare Pages, missing paths can
    resolve to the HTML fallback with HTTP 200, which makes the legacy jQuery
    success callback replace valid CSS hrefs *after* first paint. The page
    then flashes from correctly styled to completely unstyled.

    Keep the earlier CMS placeholder DOM fixes; remove ONLY the last handler
    which rewrites <link> and <script> URLs.
    """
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


class SnapshotRenderer(Renderer):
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

        self.localePages = LocalePages(self.root, site, self.routes)
        self.localePages.copyBaseline()
        normalize_static_urls(site)
        disable_obsolete_cms_asset_rewriter(site)
        FontAssets(self.root, site).apply()

        remove_engagement(site)
        PublicSite(site, self.routes).apply()

        overlay.captureArticleTemplate()
        self.blogCatalog = BlogCatalog(self.root, site, self.routes)
        freshCount = overlay.applyFreshPosts(self.blogCatalog)
        print(f'Markdown overlays: {freshCount} new locale posts')

        freshPages = (site / locale.prefix / entry.article.route / 'index.html'
                      for locale in config.locales.values()
                      for entry in self.blogCatalog.forLocale(locale.key).entries if not entry.historical)
        PublicSite(site, self.routes).apply(freshPages)

        BlogDiscovery(site, self.blogCatalog, self.routes, overlay).build()
        BlogSearch(self.root, site, config, self.blogCatalog).build()
        self.localePages.applyNavigation(BlogSidebar(site, self.blogCatalog),
                                         SocialLinks(self.blogCatalog, self.routes))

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

        # Keep current production domain intact, and refuse crawlers during review.
        # Avoid Cloudflare Pages SPA fallback serving HTML (200) for missing CSS/JS.
        # Unknown paths must return a genuine 404 instead of an index.html document.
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
