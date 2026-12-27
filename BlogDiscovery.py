"""Render public Blog navigation and lists from the unified article catalog."""

from copy import deepcopy
from math import ceil
from urllib.parse import quote

from ArticlePresentation import ArticlePresentation
from HTMLDocument import HTMLDocument


class BlogDiscovery:
    PAGE_SIZE = 5

    @staticmethod
    def _url(locale, route):
        return quote(locale.path + route, safe='/')

    @classmethod
    def plannedRoutesFor(cls, catalog):
        routes = set()
        for locale in catalog.config.locales.values():
            routes.add(locale.path + 'blog/search/')
            for group in catalog.forLocale(locale.key).groups():
                routes.add(locale.path + group)

        return frozenset(routes)

    def __init__(self, site, catalog, routes, templates, navigation):
        self.site = site
        self.catalog = catalog
        self.routes = routes
        self.templates = templates
        self.navigation = navigation
        self._cardCache = {}
        self._cardHTML = {}
        self._neighborTemplates = templates.neighbors()
        self.finalizedPaths = set()

    def _historicalCard(self, entry):
        route = entry.article.route
        cached = self._cardCache.get(route)
        if cached is not None:
            return cached

        card = HTMLDocument.parseFragment(entry.card).article
        self._cardCache[route] = card
        return card

    def _linkMetadata(self, document, locale, entry):
        factory = HTMLDocument.parseFragment('')
        info = document.select_one('.article-info')
        if info is None:
            return

        labels = {'author': '作者：', 'category': '分類：', 'tag': '標籤：'}
        for kind, prefix in labels.items():
            item = next((li for li in info.select('li') if li.get_text(strip=True).startswith(prefix)), None)
            groups = [group for group in entry.groups if group.startswith(f'blog/{kind}/')]
            if item is None or not groups:
                continue

            item.clear()
            item.append(prefix)
            for group in groups:
                link = factory.new_tag('a')
                link['href'] = self._url(locale, group)
                if kind in ('category', 'tag'):
                    link['class'] = ['postCategory' if kind == 'category' else 'postTag']
                link.string = self.catalog.labels[group]
                item.append(link)

    def _card(self, group, locale, entry):
        article = entry.article
        key = (locale.key, article.route) if entry.historical else (locale.key, group, article.route)
        rendered = self._cardHTML.get(key)
        if rendered is not None:
            return rendered

        uri = self._url(locale, article.route)
        if entry.historical:
            card = deepcopy(self._historicalCard(entry))
            anchor = card.select_one('h2.post-title a')
            anchor['href'] = uri
            anchor.string = str(article.metadata['title'])
        else:
            card = self.templates.card(group, article.metadata, uri, locale)
            self._linkMetadata(card, locale, entry)

        rendered = str(card)
        self._cardHTML[key] = rendered
        return rendered

    @staticmethod
    def _pagination(base, number, total):
        if total == 1:
            return ()

        links = []

        def append(label, page, current=False):
            href = base if page == 1 else f'{base}?page={page}'
            links.append({'label': label, 'url': href, 'current': current})

        if number > 1:
            append('‹', number - 1)

        visible = sorted({1, total, *range(max(1, number - 2), min(total, number + 2) + 1),
                          *range(1, min(total, 5) + 1)})

        previous = 0

        for page in visible:
            if previous and page > previous + 1:
                append('…', previous + 1)

            append(page, page, page == number)
            previous = page

        if number < total:
            append('›', number + 1)

        return links

    def _renderListings(self, locale, view):
        for group, entries in view.groups().items():
            label = self.catalog.labels[group] if group != 'blog/' else 'Blog'
            total = max(1, ceil(len(entries) / self.PAGE_SIZE))

            for number in range(1, total + 1):
                path = self.routes.registerListing(locale, group, number)
                selected = entries[(number - 1) * self.PAGE_SIZE:number * self.PAGE_SIZE]
                cards = [self._card(group, locale, entry) for entry in selected]
                pages = self._pagination(self._url(locale, group), number, total)
                document = self.templates.listing(group, cards, pages, label, locale)

                relative = path.relative_to(self.site).as_posix()
                self.navigation.applyDocument(document, relative, locale)
                self.templates.writeListing(path, document)
                self.finalizedPaths.add(relative)

    def _renderNeighbors(self, locale, view):
        ordered = view.recent

        for index, entry in enumerate(ordered):
            path = self.site / locale.prefix / entry.article.route / 'index.html'
            document = HTMLDocument.read(path)
            if entry.historical:
                ArticlePresentation.apply(document, entry.article)

            nav = document.select_one('.post-pagination')
            if nav is not None:
                nav.clear()
                for offset, name in ((1, 'prev'), (-1, 'next')):
                    other = index + offset
                    if not 0 <= other < len(ordered):
                        continue

                    link = deepcopy(self._neighborTemplates[name])
                    link['href'] = self._url(locale, ordered[other].article.route)
                    nav.append(link)

                if not entry.historical:
                    self._linkMetadata(document, locale, entry)

            relative = path.relative_to(self.site).as_posix()
            self.navigation.applyDocument(document, relative, locale)
            HTMLDocument.write(path, document)
            self.finalizedPaths.add(relative)

    def buildListings(self):
        for locale in self.catalog.config.locales.values():
            self._renderListings(locale, self.catalog.forLocale(locale.key))

        self.routes.finishListings()

    def buildNeighbors(self):
        for locale in self.catalog.config.locales.values():
            self._renderNeighbors(locale, self.catalog.forLocale(locale.key))
