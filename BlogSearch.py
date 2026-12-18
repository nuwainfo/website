"""Build the reader's search page from actual visible article pages."""

import json
from urllib.parse import quote

from bs4 import BeautifulSoup


class BlogSearch:
    def __init__(self, root, site, config, catalog):
        self.root = root
        self.site = site
        self.config = config
        self.catalog = catalog

    def _articles(self, locale):
        results = []

        for article in self.catalog.forLocale(locale.key).visibleArticles():
            path = self.site / locale.prefix / article.route / 'index.html'
            document = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
            title = document.select_one('article.entry .post-title')
            body = document.select_one('article.entry .post-details-content')
            if title is None or body is None:
                raise ValueError(f'Missing article content: {path}')

            route = '/' + path.parent.relative_to(self.site).as_posix() + '/'
            results.append({'title': title.get_text(' ', strip=True),
                            'body': body.get_text(' ', strip=True),
                            'url': quote(route, safe='/')})

        return results

    def _buildLocale(self, locale):
        blog = self.site / locale.prefix / 'blog'

        # The original listing provides the theme and navigation around the results.
        page = BeautifulSoup((blog / 'index.html').read_text(encoding='utf-8'),
                             'html.parser')
        page.title.string = '文章搜尋 | Nuwa Information'
        host = page.select_one('.posts-wrapper')
        host.clear()

        fragment = BeautifulSoup(
            f'<h1>文章搜尋</h1><form action="{locale.path}blog/search/" method="get">'
            '<label for="search-query">關鍵字</label><input id="search-query" name="q" type="search">'
            '<button type="submit">搜尋</button></form>'
            '<p id="search-status" role="status"></p><ul id="search-results"></ul>',
            'html.parser')
        for node in list(fragment.contents):
            host.append(node.extract())

        # A copied page is one directory deeper; all local resources and navigation
        # must be resolved at their original base.
        base = page.new_tag('base', href=locale.path + 'blog/')
        page.head.insert(0, base)
        script = page.new_tag('script', src='/static/js/blog-search.js', defer=True)
        page.body.append(script)

        directory = blog / 'search'
        directory.mkdir(exist_ok=True)
        (directory / 'index.html').write_text(str(page), encoding='utf-8')
        (directory / 'index.json').write_text(
            json.dumps(self._articles(locale), ensure_ascii=False), encoding='utf-8')

    def build(self):
        for locale in self.config.locales.values():
            self._buildLocale(locale)

        scriptPath = self.site / 'static/js/blog-search.js'
        scriptPath.write_bytes((self.root / 'hosting/blog-search.js').read_bytes())
