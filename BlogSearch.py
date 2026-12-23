"""Build the reader's search page from actual visible article pages."""

import json
from urllib.parse import quote

from HTMLDocument import HTMLDocument


class BlogSearch:
    def __init__(self, root, site, config, catalog, templates, navigation, *, revisedRoutes=()):
        self.root = root
        self.site = site
        self.config = config
        self.catalog = catalog
        self.templates = templates
        self.navigation = navigation
        self._historicalText = {}
        self.revisedRoutes = frozenset(revisedRoutes)

    def _extractArticleText(self, path):
        document = HTMLDocument.read(path)
        title = document.select_one('article.entry .post-title')
        body = document.select_one('article.entry .post-details-content')
        if title is None or body is None:
            raise ValueError(f'Missing article content: {path}')

        return title.get_text(' ', strip=True), body.get_text(' ', strip=True)

    def _articles(self, locale):
        results = []

        for entry in self.catalog.forLocale(locale.key).entries:
            article = entry.article
            path = self.site / locale.prefix / article.route / 'index.html'
            if entry.historical and article.route not in self.revisedRoutes:
                titleText, bodyText = entry.searchText
            elif entry.historical:
                extracted = self._historicalText.get(article.route)
                if extracted is None:
                    extracted = self._extractArticleText(path)
                    self._historicalText[article.route] = extracted
                titleText, bodyText = extracted
            else:
                titleText, bodyText = self._extractArticleText(path)

            route = '/' + path.parent.relative_to(self.site).as_posix() + '/'
            results.append({'title': titleText, 'body': bodyText, 'url': quote(route, safe='/')})

        return results

    def _buildLocale(self, locale):
        blog = self.site / locale.prefix / 'blog'

        page = self.templates.search(locale)
        # A copied page is one directory deeper; all local resources and navigation
        # must be resolved at their original base.
        base = page.new_tag('base', href=locale.path + 'blog/')
        page.head.insert(0, base)
        self.navigation.applyDocument(page, f'{locale.prefix}/blog/search/index.html', locale)
        script = page.new_tag('script', src='/static/js/blog-search.js', defer=True)
        page.body.append(script)

        directory = blog / 'search'
        HTMLDocument.write(directory / 'index.html', page)
        (directory / 'index.json').write_text(
            json.dumps(self._articles(locale), ensure_ascii=False), encoding='utf-8')

    def build(self):
        for locale in self.config.locales.values():
            self._buildLocale(locale)

        scriptPath = self.site / 'static/js/blog-search.js'
        scriptPath.write_bytes((self.root / 'hosting/blog-search.js').read_bytes())
