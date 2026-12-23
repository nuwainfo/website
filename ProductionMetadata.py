"""Publish only public canonical routes and a sitemap for the production website."""

from urllib.parse import quote, urljoin
from xml.etree import ElementTree

from nuwa_cms import Sitemap

from HTMLDocument import HTMLDocument


class ProductionMetadata:
    def __init__(self, site, routes, catalog, fallbackPaths, analytics, *, translatedCorporateRoutes=()):
        self.site = site
        self.routes = routes
        self.catalog = catalog
        self.config = routes.config
        self.fallbackPaths = fallbackPaths
        self.analytics = analytics
        self.translatedCorporateRoutes = frozenset(translatedCorporateRoutes)

    def _reviewRoutes(self):
        return {quote(locale.path + article.route, safe='/')
                for locale in self.config.locales.values()
                for article in self.catalog.forLocale(locale.key).visibleArticles()
                if not article.isPublished}

    def _publicPages(self, locale):
        directory = self.site / locale.prefix
        blog = directory / 'blog'
        corporate = (page for page in directory.rglob('index.html')
                     if page.is_file() and not page.is_relative_to(blog))
        listings = (self.site / path for path in sorted(self.routes.generatedFiles)
                    if path.startswith(locale.prefix + '/'))
        articles = (directory / article.route / 'index.html'
                    for article in self.catalog.forLocale(locale.key).visibleArticles())

        yield from corporate
        yield from listings
        yield from articles
        yield blog / 'search/index.html'

    @staticmethod
    def _setCanonical(document, url, indexable):
        for link in document.head.select('link[rel="canonical"], meta[name="robots"]'):
            link.decompose()

        document.head.append(document.new_tag('link', rel='canonical', href=url))
        if not indexable:
            document.head.append(document.new_tag('meta', attrs={
                'name': 'robots', 'content': 'noindex, follow'}))

    def _setCorporateAlternates(self, document, route):
        for link in document.head.select('link[rel="alternate"][hreflang]'):
            link.decompose()

        for edition in self.config.locales.values():
            alternate = self.config.pathForLocale(route, edition.key)
            document.head.append(document.new_tag('link', rel='alternate', hreflang=edition.language,
                                                  href=urljoin(self.config.siteURL, alternate)))

        default = self.config.pathForLocale(route, self.config.defaultLocale)
        document.head.append(document.new_tag('link', rel='alternate', hreflang='x-default',
                                              href=urljoin(self.config.siteURL, default)))

    def write(self):
        reviewRoutes = self._reviewRoutes()
        ElementTree.register_namespace('', Sitemap.NAMESPACE)
        sitemap = ElementTree.Element(f'{{{Sitemap.NAMESPACE}}}urlset')
        locations = set()

        for locale in self.config.locales.values():
            for page in self._publicPages(locale):
                document = HTMLDocument.read(page)
                if not document.head or HTMLDocument.isRefreshRedirect(document):
                    continue

                relative = page.relative_to(self.site).as_posix()
                route = self.routes.publicURL(relative)
                localRoute = route[len(locale.path):]
                if localRoute in self.routes.policy.redirects or localRoute in self.routes.policy.retired:
                    continue

                fallback = relative in self.fallbackPaths
                canonicalRoute = self.config.pathForLocale(route, self.config.defaultLocale) if fallback else route
                canonical = urljoin(self.config.siteURL, canonicalRoute)
                indexable = not fallback and route not in reviewRoutes and route != locale.path + 'blog/search/'
                self._setCanonical(document, canonical, indexable)
                if indexable and localRoute in self.translatedCorporateRoutes:
                    self._setCorporateAlternates(document, route)

                self.analytics.apply(document)

                HTMLDocument.write(page, document)

                if indexable:
                    if canonical in locations:
                        raise ValueError(f'Duplicate public sitemap URL: {canonical}')

                    locations.add(canonical)
                    entry = ElementTree.SubElement(sitemap, f'{{{Sitemap.NAMESPACE}}}url')
                    ElementTree.SubElement(entry, f'{{{Sitemap.NAMESPACE}}}loc').text = canonical

        ElementTree.ElementTree(sitemap).write(self.site / 'sitemap.xml',
                                               encoding='utf-8', xml_declaration=True)
