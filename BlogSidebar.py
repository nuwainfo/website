"""Render the TopTen Blog sidebar from the current locale article catalog."""

from urllib.parse import quote

from bs4 import BeautifulSoup


class BlogSidebar:
    def __init__(self, site, catalog):
        self.site = site
        self.catalog = catalog

    @staticmethod
    def _url(locale, route):
        return quote(locale.path + route, safe='/')

    def _categories(self, document, locale, groups):
        host = document.select_one('.w-post-category .post-category-wrapper')
        if host is None:
            return

        sample = host.select_one('.post-category-item')
        if sample is None:
            return

        template = str(sample)
        host.clear()
        for group, entries in groups.items():
            if not group.startswith('blog/category/'):
                continue

            item = BeautifulSoup(template, 'html.parser').select_one('.post-category-item')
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

            host.append(item)

    def _tags(self, document, locale, groups):
        host = document.select_one('.w-popular-tags .tags-list')
        if host is None:
            return

        host.clear()
        for group in ['blog/', *[key for key in groups if key.startswith('blog/tag/')]]:
            item = document.new_tag('li')
            anchor = document.new_tag('a', href=self._url(locale, group))
            anchor.string = self.catalog.labels.get(group, '所有')
            if group != 'blog/':
                count = document.new_tag('span')
                count.string = str(len(groups[group]))
                anchor.append(count)

            item.append(anchor)
            host.append(item)

    def _latest(self, document, locale, entries):
        host = document.select_one('.w-latest-news')
        if host is None:
            return

        samples = host.select('.latest-news-wrap')
        if not samples:
            return

        template = str(samples[0])
        for sample in samples:
            sample.decompose()

        button = host.select_one('a.crumina-button')
        if button:
            button['href'] = self._url(locale, 'blog/')

        for entry in entries[:5]:
            article = entry.article
            item = BeautifulSoup(template, 'html.parser').select_one('.latest-news-wrap')
            anchor = item.select_one('a.post-title')
            anchor['href'] = self._url(locale, article.route)
            anchor.string = str(article.metadata['title'])
            item.select_one('.post-time-reading').string = str(article.publishedDate)
            if button:
                button.insert_before(item)
            else:
                host.append(item)

    def apply(self):
        for locale in self.catalog.config.locales.values():
            view = self.catalog.forLocale(locale.key)
            groups = view.groups()
            groups = dict(sorted(groups.items(), key=lambda item: (-len(item[1]), item[0])))

            for path in (self.site / locale.prefix).rglob('*.html'):
                if not path.is_file():
                    continue

                document = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
                if not document.select_one('.w-post-category, .w-popular-tags, .w-latest-news'):
                    continue

                self._categories(document, locale, groups)
                self._tags(document, locale, groups)
                self._latest(document, locale, view.recent)
                path.write_text(str(document), encoding='utf-8')
