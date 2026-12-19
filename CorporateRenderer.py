"""Publish the corporate website from its baseline and current content."""
from __future__ import annotations

from pathlib import Path

from nuwa_cms import Renderer

from BlogCatalog import BlogCatalog
from BlogTemplates import BlogTemplates
from BlogDiscovery import BlogDiscovery
from BlogSearch import BlogSearch
from BlogSidebar import BlogSidebar
from CorporateSources import CorporateSources
from LocalePages import LocalePages, PageNavigation
from NuwaArticleCatalog import NuwaArticleCatalog
from ProductionMetadata import ProductionMetadata
from PublicAnalytics import PublicAnalytics
from PublicPolicy import PublicPolicy
from PublicSite import PublicSite
from SiteConfig import NuwaSiteConfig
from SitePublishing import SitePublishing
from SocialLinks import SocialLinks

class CorporateRenderer(Renderer):
    def __init__(self, root: Path, *, production=False):
        self.root = root
        self.production = production

    def prepare(self):
        NuwaArticleCatalog.validateSources(self.root, NuwaSiteConfig(self.root).locales)

    def render(self, output):
        site = output.directory
        config = NuwaSiteConfig(self.root)
        sources = CorporateSources(self.root, output)
        self.routes = sources.write(config, PublicPolicy(self.root))

        editedPages = sources.pages.editedPages
        sources.normalizeEditedPages(editedPages)

        publicSite = PublicSite(site, self.routes)
        publicSite.apply(editedPages)

        self.localePages = LocalePages(self.root, site, self.routes)
        self.localePages.copyBaseline()

        blogTemplates = BlogTemplates(sources.pages, sources.styleVersion)
        self.blogCatalog = BlogCatalog(self.root, site, self.routes)
        freshCount = blogTemplates.writeArticles(site, self.blogCatalog)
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
        discovery = BlogDiscovery(site, self.blogCatalog, self.routes, blogTemplates, navigation)
        discovery.buildListings()
        revisedRoutes = (page.parent.relative_to(site / self.blogCatalog.default.prefix).as_posix() + '/'
                         for page in editedPages if '/blog/' in page.as_posix())
        BlogSearch(self.root, site, config, self.blogCatalog, blogTemplates, navigation,
                   revisedRoutes=revisedRoutes).build()
        discovery.buildNeighbors()
        self.localePages.applyNavigation(navigation, skipPaths=discovery.finalizedPaths)

        home = site / 'zh-hant' / 'index.html'
        if not home.is_file():
            raise AssertionError('Missing original Traditional Chinese homepage')

        articleCount = len(list((site / 'zh-hant' / 'blog').rglob('index.html')))
        print(f'Corporate site ready: {articleCount} Traditional Chinese blog-related routes')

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
