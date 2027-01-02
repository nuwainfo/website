"""Publish the corporate website from its baseline and current content."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urljoin

from nuwa_cms import Renderer, RobotsFile, Sitemap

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
        sources = CorporateSources(self.root, output, config)
        self.routes = sources.write(config, PublicPolicy(self.root))

        editedPages = sources.pages.editedPages
        sources.normalizeEditedPages(editedPages)

        publicSite = PublicSite(site, self.routes)
        publicSite.apply(editedPages)

        self.localePages = LocalePages(self.root, site, self.routes)
        self.localePages.copyBaseline()
        self.localePages.fallbackPaths.update(sources.pages.fallbackPages)
        self.translatedCorporateRoutes = frozenset(sources.pages.translatedCorporateRoutes)

        blogTemplates = BlogTemplates(sources.pages, sources.styleVersion)
        self.blogCatalog = BlogCatalog(self.root, site, self.routes)
        freshCount = blogTemplates.writeArticles(site, self.blogCatalog)
        print(f'Markdown overlays: {freshCount} new locale posts')

        freshPages = (site / locale.prefix / entry.article.route / 'index.html'
                      for locale in config.locales.values()
                      for entry in self.blogCatalog.forLocale(locale.key).entries if not entry.historical)
        publicSite.apply(freshPages)

        articleRoutes = {
            locale.key: frozenset(entry.article.route
                                  for entry in self.blogCatalog.forLocale(locale.key).entries
                                  if locale.key == config.defaultLocale or not entry.historical)
            for locale in config.locales.values()
        }
        navigation = PageNavigation(
            site, self.routes, BlogSidebar(site, self.blogCatalog),
            SocialLinks(self.blogCatalog, self.routes, sources.pages.copy),
            switcherScript=self.localePages.installSwitcher(),
            plannedRoutes=BlogDiscovery.plannedRoutesFor(self.blogCatalog),
            articleRoutes=articleRoutes,
        )
        discovery = BlogDiscovery(site, self.blogCatalog, self.routes, blogTemplates, navigation)
        discovery.buildListings()
        defaultPages = site / self.blogCatalog.default.prefix
        revisedRoutes = (page.parent.relative_to(defaultPages).as_posix() + '/'
                         for page in editedPages if page.is_relative_to(defaultPages / 'blog'))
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
            analytics = PublicAnalytics.read(self.root, self.routes.config)
            analytics.install(output.directory)
            ProductionMetadata(output.directory, self.routes, self.blogCatalog,
                               self.localePages.fallbackPaths, analytics,
                               translatedCorporateRoutes=self.translatedCorporateRoutes).write()

    def writeHostingFiles(self, output):
        site = output.directory

        # Avoid Cloudflare Pages SPA fallback serving HTTP 200 HTML for missing assets.
        (site / '404.html').write_text(
            '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
            '<meta name="robots" content="noindex"><title>404 | Nuwa</title></head>'
            '<body><h1>404 - Page not found</h1><p><a href="/zh-hant/">Home</a></p></body></html>\n',
            encoding='utf-8',
        )

        if self.production:
            config = NuwaSiteConfig(self.root)
            RobotsFile.writePublic(site, [urljoin(config.siteURL, Sitemap.FILENAME)])
            headers = '/*\n  X-Content-Type-Options: nosniff\n'
        else:
            RobotsFile.writePrivate(site)
            headers = '/*\n  X-Robots-Tag: noindex, nofollow\n'

        (site / '_headers').write_text(headers, encoding='utf8')
        (site / '_redirects').write_text('# Legacy public routes are handled by the Pages worker.\n', encoding='utf8')
        self.routes.writeWorker(self.root, production=self.production)
