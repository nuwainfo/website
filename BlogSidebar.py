"""Render and cache TopTen Blog sidebar sections per locale."""

from copy import deepcopy
from urllib.parse import quote

from BlogChrome import BlogChrome
from HTMLDocument import HTMLDocument


class BlogSidebar:
    @staticmethod
    def _url(locale, route):
        return quote(locale.path + route, safe='/')

    def __init__(self, site, catalog):
        self.site = site
        self.catalog = catalog
        self._groupsCache = {}
        self._categoryCache = {}
        self._tagCache = {}
        self._latestCache = {}

    def _groupsForLocale(self, locale):
        cached = self._groupsCache.get(locale.key)
        if cached is not None:
            return cached

        view = self.catalog.forLocale(locale.key)
        groups = dict(sorted(view.groups().items(), key=lambda item: (-len(item[1]), item[0])))
        self._groupsCache[locale.key] = groups
        return groups

    def _categoryItems(self, locale, template, groups):
        key = (locale.key, template)
        cached = self._categoryCache.get(key)
        if cached is not None:
            return cached

        items = []

        for group, entries in groups.items():
            if not group.startswith('blog/category/'):
                continue

            item = HTMLDocument.parseFragment(template).select_one('.post-category-item')
            item.select_one('.post-category-count').string = str(len(entries))
            anchor = item.a
            icon = anchor.select_one('svg')
            if icon:
                icon.extract()

            anchor.clear()
            anchor['href'] = self._url(locale, group)
            anchor.append(self.catalog.labels[group])
            if icon:
                anchor.append(icon)

            items.append(item)

        result = tuple(items)
        self._categoryCache[key] = result
        return result

    def _tagItems(self, locale, groups):
        cached = self._tagCache.get(locale.key)
        if cached is not None:
            return cached

        factory = HTMLDocument.parseFragment('')
        items = []

        for group in ['blog/', *[key for key in groups if key.startswith('blog/tag/')]]:
            item = factory.new_tag('li')
            anchor = factory.new_tag('a', href=self._url(locale, group))
            anchor.string = (BlogChrome.allArticlesLabel(locale) if group == 'blog/' and locale.key != 'zh-hant'
                             else self.catalog.labels.get(group, '所有'))
            if group != 'blog/':
                count = factory.new_tag('span')
                count.string = str(len(groups[group]))
                anchor.append(count)

            item.append(anchor)
            items.append(item)

        result = tuple(items)
        self._tagCache[locale.key] = result
        return result

    def _latestItems(self, locale, template, entries):
        key = (locale.key, template)
        cached = self._latestCache.get(key)
        if cached is not None:
            return cached

        items = []

        for entry in entries[:5]:
            article = entry.article
            item = HTMLDocument.parseFragment(template).select_one('.latest-news-wrap')
            anchor = item.select_one('a.post-title')
            anchor['href'] = self._url(locale, article.route)
            anchor.string = str(article.metadata['title'])

            reading = item.select_one('.post-time-reading')
            for node in list(reading.contents):
                if node.name != 'svg':
                    node.extract()
            reading.append(' ' + str(article.publishedDate))

            items.append(item)

        result = tuple(items)
        self._latestCache[key] = result
        return result

    def _categories(self, document, locale, groups):
        host = document.select_one('.w-post-category .post-category-wrapper')
        if host is None:
            return

        sample = host.select_one('.post-category-item')
        if sample is None:
            return

        items = self._categoryItems(locale, str(sample), groups)
        host.clear()
        for item in items:
            host.append(deepcopy(item))

    def _tags(self, document, locale, groups):
        host = document.select_one('.w-popular-tags .tags-list')
        if host is None:
            return

        items = self._tagItems(locale, groups)
        host.clear()
        for item in items:
            host.append(deepcopy(item))

    def _latest(self, document, locale, entries):
        host = document.select_one('.w-latest-news')
        if host is None:
            return

        samples = host.select('.latest-news-wrap')
        if not samples:
            return

        items = self._latestItems(locale, str(samples[0]), entries)
        for sample in samples:
            sample.decompose()

        button = host.select_one('a.crumina-button')
        if button:
            button['href'] = self._url(locale, 'blog/')

        for item in items:
            cloned = deepcopy(item)
            if button:
                button.insert_before(cloned)
            else:
                host.append(cloned)

    def applyDocument(self, document, locale):
        if not document.select_one('.w-post-category, .w-popular-tags, .w-latest-news'):
            return

        view = self.catalog.forLocale(locale.key)
        groups = self._groupsForLocale(locale)

        self._categories(document, locale, groups)
        self._tags(document, locale, groups)
        self._latest(document, locale, view.recent)
