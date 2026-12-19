"""Unify published historical articles and reviewed Markdown posts."""

from collections import defaultdict
from dataclasses import dataclass
import shutil

from nuwa_cms import Article, ArticleIndex, MarkdownDocument

from CorporateRecords import CorporateRecords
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
    searchText: tuple = ()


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
    def __init__(self, root, site, routes):
        self.root = root
        self.site = site
        self.routes = routes
        self.config = routes.config
        self.policy = routes.policy
        self.default = self.config.locales[self.config.defaultLocale]
        records = CorporateRecords(root)
        taxonomy = records.settings('blog-taxonomy.json')
        self.labels = taxonomy['labels']
        self.groupByLabel = {(entry['kind'], entry['label']): entry['route'] for entry in taxonomy['groups']}

        self.historical = self._historicalArticles(records)
        self.locales = {locale.key: self._buildLocale(locale)
                        for locale in self.config.locales.values()}

    def _historicalArticles(self, records):
        entries = {entry['route']: entry for entry in records.read('catalog')}
        sources = {}

        for path in sorted((self.root / 'content' / self.default.key / 'blog/archive').glob('*.md')):
            document = MarkdownDocument.read(path)
            metadata = dict(document.metadata, status='published', draft=False)
            metadata.setdefault('description', '')
            article = HistoricalArticle(document.path, metadata, document.body)
            if article.route in sources:
                raise ValueError(f'Duplicate historical article: {article.route}')

            sources[article.route] = article

        missing = set(sources) - set(entries)
        if missing:
            raise ValueError(f'Historical articles have no route record: {sorted(missing)}')

        for route in set(entries) - set(sources):
            for locale in self.config.locales.values():
                article = self.site / locale.prefix / route
                if article.is_dir():
                    shutil.rmtree(article)

        return [BlogEntry(sources[route], tuple(record['groups']), True, record['card'],
                          (record['search_title'], record['search_body']))
                for route, record in entries.items() if route in sources]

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
