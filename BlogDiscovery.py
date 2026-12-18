"""Render public Blog navigation and lists from the unified article catalog."""

from math import ceil
from urllib.parse import quote

from bs4 import BeautifulSoup

from BlogCatalog import BlogCatalog


class BlogDiscovery:
    PAGE_SIZE = 5

    def __init__(self, site, catalog, routes, overlay):
        self.site = site
        self.catalog = catalog
        self.routes = routes
        self.overlay = overlay
        self.neighborTemplates = self._neighborTemplates()

    @staticmethod
    def _read(path):
        return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')

    @staticmethod
    def _write(path, document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(document), encoding='utf-8')

    @staticmethod
    def _url(locale, route):
        return quote(locale.path + route, safe='/')

    def _card(self, document, locale, entry):
        article = entry.article
        uri = self._url(locale, article.route)
        if entry.historical:
            card = BeautifulSoup(entry.card, 'html.parser').article
            anchor = card.select_one('h2.post-title a')
            anchor['href'] = uri
            anchor.string = str(article.metadata['title'])
        else:
            card = self.overlay.newArticleCard(document, article.metadata, uri)
            self._linkMetadata(card, locale, entry)

        return card

    def _linkMetadata(self, document, locale, entry):
        factory = BeautifulSoup('', 'html.parser')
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

    def _pagination(self, document, host, base, number, total):
        nav = document.new_tag('nav', attrs={'class': 'page-navigation', 'aria-label': 'Pagination'})

        def append(label, page, current=False):
            href = base if page == 1 else f'{base}?page={page}'
            link = document.new_tag('a', href=href, attrs={'class': 'page-numbers'})
            if current:
                link['class'].append('current')
                link['aria-current'] = 'page'

            link.string = str(label)
            nav.append(link)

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

        if total > 1:
            host.append(nav)

    def _listing(self, locale, group, entries, template, number, total):
        document = BeautifulSoup(template, 'html.parser')
        host = document.select_one('.posts-wrapper')
        cards = [self._card(document, locale, entry)
                 for entry in entries[(number - 1) * self.PAGE_SIZE:number * self.PAGE_SIZE]]

        for node in host.select('article.entry.post-standard, nav.page-navigation'):
            node.decompose()

        for card in cards:
            host.append(card)

        self._pagination(document, host, self._url(locale, group), number, total)
        return document

    def _renderListings(self, locale, view):
        main = self.site / locale.prefix / 'blog/index.html'
        defaultTemplate = main.read_text(encoding='utf-8')

        for group, entries in view.groups().items():
            base = self.site / locale.prefix / group / 'index.html'
            isNew = not base.is_file()
            template = defaultTemplate if isNew else base.read_text(encoding='utf-8')
            total = max(1, ceil(len(entries) / self.PAGE_SIZE))

            for number in range(1, total + 1):
                path = self.routes.registerListing(locale, group, number)
                document = self._listing(locale, group, entries, template, number, total)
                if group != 'blog/' and isNew:
                    label = self.catalog.labels[group]
                    document.title.string = f'{label} | Nuwa Information'
                    heading = document.select_one('.crumina-stunning-header h1')
                    if heading:
                        heading.string = label

                self._write(path, document)

    def _neighborTemplates(self):
        for entry in self.catalog.historical:
            path = self.site / self.catalog.default.prefix / entry.article.route / 'index.html'
            document = self._read(path)
            links = [document.select_one('.post-pagination .btn-' + name + '-wrap')
                     for name in ('prev', 'next')]
            if all(links):
                return dict(zip(('prev', 'next'), map(str, links)))

        document = self.overlay.navigationTemplate
        links = [document.select_one('.post-pagination .btn-' + name + '-wrap')
                 for name in ('prev', 'next')]
        if not all(links):
            raise ValueError('Missing article navigation template')

        return dict(zip(('prev', 'next'), map(str, links)))

    def _renderNeighbors(self, locale, view):
        ordered = view.recent

        for index, entry in enumerate(ordered):
            path = self.site / locale.prefix / entry.article.route / 'index.html'
            document = self._read(path)
            nav = document.select_one('.post-pagination')
            if nav is None:
                continue

            nav.clear()
            for offset, name in ((1, 'prev'), (-1, 'next')):
                other = index + offset
                if not 0 <= other < len(ordered):
                    continue

                link = BeautifulSoup(self.neighborTemplates[name], 'html.parser').a
                link['href'] = self._url(locale, ordered[other].article.route)
                nav.append(link)

            if not entry.historical:
                self._linkMetadata(document, locale, entry)

            self._write(path, document)

    def build(self):
        for locale in self.catalog.config.locales.values():
            view = self.catalog.forLocale(locale.key)
            self._renderListings(locale, view)
            self._renderNeighbors(locale, view)

        self.routes.finishListings()
