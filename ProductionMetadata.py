"""Publish canonical URLs and a sitemap for the approved public website."""

from urllib.parse import quote, urljoin
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from nuwa_cms import Sitemap

from NuwaArticleCatalog import NuwaArticleCatalog
from SiteConfig import NuwaSiteConfig


class ProductionMetadata:
    def __init__(self, root, site, fallbackPaths):
        self.root = root
        self.site = site
        self.config = NuwaSiteConfig(root)
        self.fallbackPaths = fallbackPaths

    def _reviewRoutes(self):
        routes = set()
        for locale in self.config.locales.values():
            catalog = NuwaArticleCatalog(self.root, locale.key)
            for article in catalog.visibleArticles():
                if not article.isPublished:
                    routes.add(locale.path + article.route)

        return routes

    def _setCanonical(self, document, url, indexable):
        for link in document.head.select('link[rel="canonical"], meta[name="robots"]'):
            link.decompose()

        document.head.append(document.new_tag('link', rel='canonical', href=url))

        if not indexable:
            document.head.append(document.new_tag('meta', attrs={
                'name': 'robots', 'content': 'noindex, follow'}))

    def write(self):
        reviewRoutes = self._reviewRoutes()
        ElementTree.register_namespace('', Sitemap.NAMESPACE)
        sitemap = ElementTree.Element(f'{{{Sitemap.NAMESPACE}}}urlset')

        for locale in self.config.locales.values():
            directory = self.site / locale.prefix
            for page in sorted(directory.rglob('index.html')):
                if not page.is_file():
                    continue

                document = BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser')
                if not document.head or document.head.select_one('meta[http-equiv="refresh" i]'):
                    continue

                route = '/' + page.parent.relative_to(self.site).as_posix() + '/'
                fallback = page.relative_to(self.site).as_posix() in self.fallbackPaths
                canonicalRoute = self.config.pathForLocale(route, self.config.defaultLocale) if fallback else route
                canonical = urljoin(self.config.siteURL, quote(canonicalRoute, safe='/'))
                indexable = not fallback and route not in reviewRoutes and route != locale.path + 'blog/search/'
                self._setCanonical(document, canonical, indexable)
                page.write_text(str(document), encoding='utf-8')

                if indexable:
                    entry = ElementTree.SubElement(sitemap, f'{{{Sitemap.NAMESPACE}}}url')
                    ElementTree.SubElement(entry, f'{{{Sitemap.NAMESPACE}}}loc').text = canonical

        ElementTree.ElementTree(sitemap).write(self.site / 'sitemap.xml',
                                               encoding='utf-8', xml_declaration=True)
