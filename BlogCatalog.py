"""Unify published historical articles and reviewed Markdown posts."""

from collections import defaultdict
from dataclasses import dataclass
import shutil
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from nuwa_cms import Article, ArticleIndex, MarkdownDocument

from NuwaArticleCatalog import NuwaArticleCatalog


class HistoricalArticle(Article):
    @property
    def slug(self):
        return self.metadata['slug']


@dataclass
class BlogEntry:
    article: Article
    groups: tuple
    historical: bool
    card: str = ''


class LocaleBlogCatalog:
    def __init__(self, entries):
        self.entries = tuple(entries)
        self._ordered = ArticleIndex(self.entries, articleOf=lambda entry: entry.article).featuredFirst
        self._recent = sorted(self.entries, key=lambda entry: entry.article.publishedDate, reverse=True)
        self._groups = self._indexGroups()

    def readArticles(self):
        return (entry.article for entry in self.entries)

    def visibleArticles(self):
        return self.readArticles()

    @property
    def ordered(self):
        return self._ordered

    @property
    def recent(self):
        return self._recent

    def groups(self):
        return self._groups

    def _indexGroups(self):
        result = defaultdict(list, {'blog/': []})
        for entry in self.ordered:
            result['blog/'].append(entry)
            for group in entry.groups:
                result[group].append(entry)

        return result


class BlogCatalog:
    CARD = '.posts-wrapper article.entry.post-standard'

    def __init__(self, root, site, routes):
        self.root = root
        self.site = site
        self.routes = routes
        self.config = routes.config
        self.policy = routes.policy
        self.default = self.config.locales[self.config.defaultLocale]
        self.labels = {}
        self.groupByLabel = {}

        self._readBaseline()
        self.locales = {locale.key: self._buildLocale(locale)
                        for locale in self.config.locales.values()}

    def _route(self, href, relative):
        url = urlsplit(urljoin(self.routes.ORIGIN + '/' + relative, href))
        path = unquote(url.path).removesuffix('index.html')
        locale = self.config.localeForPath(path)
        if url.netloc != urlsplit(self.routes.ORIGIN).netloc or locale is None:
            raise ValueError(f'Unexpected captured Blog link: {href}')

        return path[len(locale.path):]

    def _cards(self, path):
        document = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
        return [card for card in document.select(self.CARD)
                if card.select_one('h2.post-title a[href]')]

    def _recordLabels(self, card, relative):
        selectors = {'author': 'a.post-author-name', 'category': 'a.postCategory',
                     'tag': 'a.postTag'}
        for kind, selector in selectors.items():
            for anchor in card.select(selector):
                group = self._route(anchor['href'], relative)
                label = anchor.get_text(' ', strip=True)
                self.labels[group] = label
                self.groupByLabel[(kind, label.casefold())] = group

    def _readBaseline(self):
        groups = defaultdict(dict)
        blog = self.site / self.default.prefix / 'blog'
        candidates = [blog / 'index.html', *blog.glob('*/*/index.html')]

        for path in candidates:
            if path.is_file() and self._cards(path):
                relative = path.relative_to(self.site).as_posix()
                group = self._route('/' + relative, relative)
                groups[group][1] = path

        for key, target in self.routes.pages.items():
            path, query = key.split('?', 1)
            group = self._route(path, self.default.prefix + '/blog/index.html')
            if group != 'blog/' and not group.startswith(('blog/author/', 'blog/category/', 'blog/tag/')):
                continue

            number = int(query.split('=', 1)[1])
            asset = self.site / unquote(target).lstrip('/')
            if asset.is_dir():
                asset /= 'index.html'
            elif not asset.is_file():
                asset = asset.with_suffix('.html')

            if number != 1 or number not in groups[group]:
                groups[group][number] = asset

        main = groups.pop('blog/')
        self.legacyCards = {}

        for _, path in sorted(main.items()):
            relative = path.relative_to(self.site).as_posix()
            for card in self._cards(path):
                route = self._route(card.select_one('h2.post-title a')['href'], relative)
                self._recordLabels(card, relative)
                self.legacyCards[route] = str(card)

        memberships = defaultdict(list)

        for group, pages in groups.items():
            for _, path in sorted(pages.items()):
                relative = path.relative_to(self.site).as_posix()
                for card in self._cards(path):
                    route = self._route(card.select_one('h2.post-title a')['href'], relative)
                    if group not in memberships[route]:
                        memberships[route].append(group)

        sources = {}

        for path in sorted((self.root / 'content' / self.default.key / 'blog/archive').glob('*.md')):
            document = MarkdownDocument.read(path)
            metadata = dict(document.metadata, status='published', draft=False)
            metadata.setdefault('description', '')
            article = HistoricalArticle(document.path, metadata, document.body)
            if article.route in sources:
                raise ValueError(f'Duplicate historical article: {article.route}')

            sources[article.route] = article

        missing = set(sources) - set(self.legacyCards)
        if missing:
            raise ValueError(f'Historical articles have no captured page: {sorted(missing)}')

        for route in set(self.legacyCards) - set(sources):
            for locale in self.config.locales.values():
                article = self.site / locale.prefix / route
                if article.is_dir():
                    shutil.rmtree(article)

        self.historical = [BlogEntry(sources[route], tuple(memberships[route]), True, card)
                           for route, card in self.legacyCards.items() if route in sources]

    def _group(self, kind, label):
        key = kind, label.casefold()
        if key in self.groupByLabel:
            return self.groupByLabel[key]

        if '/' in label or label in ('.', '..') or not label.strip():
            raise ValueError(f'Invalid Blog {kind}: {label}')

        group = f'blog/{kind}/{label}/'
        self.groupByLabel[key] = group
        self.labels[group] = label
        return group

    def _buildLocale(self, locale):
        entries = list(self.historical)
        for article in NuwaArticleCatalog(self.root, locale.key).visibleArticles():
            author = str(article.metadata.get('author', 'Nuwa Information'))
            groups = [self._group('author', author)]
            for label in article.categories:
                groups.append(self._group('category', label))
                groups.extend(self._group('category', parent)
                              for parent in self.policy.categoryParents.get(label, ()))
            groups.extend(self._group('tag', label) for label in article.tags)

            entries.append(BlogEntry(article, tuple(dict.fromkeys(groups)), False))

        return LocaleBlogCatalog(entries)

    def forLocale(self, localeKey):
        return self.locales[localeKey]
