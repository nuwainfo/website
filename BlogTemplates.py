"""Render article, card and adjacent-link components from explicit inputs."""


import re

import mistune

from BlogChrome import BlogChrome
from HTMLDocument import HTMLDocument


class BlogTemplates:
    _LAYOUT_SPACING = re.compile(
        r'(<div [^>]*\bposts-wrapper\b[^>]*>|<div class="post-content">|</div>)'
        r'(\n{2,})(?=<!--(?: /PAGE NAVIGATION |<div class="post-content">|original)-->)'
    )
    _LAYOUT_BREAK = re.compile(r'<!--nuwa-layout-space:(\d+)-->')

    def __init__(self, pages, styleVersion):
        self.pages = pages
        self.styleVersion = styleVersion
        self.articleLayout = pages.records.settings('fresh-article.json')
        self.cardLayouts = pages.records.settings('fresh-cards.json')
        self.listings = {entry['route']: entry for entry in pages.records.read('listings')}
        self.markdown = mistune.create_markdown(escape=False, plugins=['table', 'strikethrough'])

    @staticmethod
    def _labels(value):
        names = [value] if isinstance(value, str) else (value or [])
        return '、'.join(str(name) for name in names)

    @classmethod
    def _fields(cls, meta):
        return {
            'title': str(meta.get('title', 'Untitled')),
            'author': str(meta.get('author', 'Nuwa Information')),
            'date': str(meta.get('date', '')),
            'categories': cls._labels(meta.get('categories')),
            'tags': cls._labels(meta.get('tags')),
            'description': str(meta.get('description', '')),
        }

    def card(self, group, meta, uri, locale):
        layout = self.cardLayouts.get(group, self.cardLayouts['blog/'])
        fields = self._fields(meta)
        cover = str(meta.get('featured_image', ''))

        html = self.pages.render(
            'article-card.html',
            **fields,
            variant=layout['variant'],
            cover=cover or layout['fallback_image'],
            alt=fields['title'] if cover else layout['fallback_alt'],
            cardroute=uri,
            site_locale=locale.key,
        )

        return HTMLDocument.parseTemplatedFragment(html).article

    def listing(self, group, cards, pagination, label, locale):
        layout = self.listings.get(group, self.listings['blog/'])
        title = f'{label} | Nuwa Information'
        heading = label if group not in self.listings else None
        html = self.pages.render('listing.html', listing=layout, page={**layout['layout'], 'lang': locale.language},
                                 label=heading, page_title=title, cards=cards, pages=pagination,
                                 site_locale=locale.key)
        # The composed template contains spacing previously emitted by separate DOM nodes.
        html = self._LAYOUT_SPACING.sub(lambda region: region[1] + f'<!--nuwa-layout-space:{len(region[2])}-->', html)
        return HTMLDocument.parse(self.pages.applyStylesheetVersion(html, self.styleVersion))

    @classmethod
    def writeListing(cls, path, document):
        html = cls._LAYOUT_BREAK.sub(lambda marker: '\n' * int(marker[1]), str(document))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding='utf8')

    def search(self, locale):
        labels = BlogChrome.searchLabels(locale)
        layout = self.listings['blog/']['layout']
        html = self.pages.render('search-page.html', page={**layout, 'lang': locale.language},
                                 page_title=labels['heading'] + ' | Nuwa Information', locale=locale,
                                 searchLabels=labels, site_locale=locale.key)
        return HTMLDocument.parse(self.pages.applyStylesheetVersion(html, self.styleVersion))

    def neighbors(self):
        return {name: HTMLDocument.parseFragment(self.pages.render(f'neighbor-{name}.html', url='')).a
                for name in ('prev', 'next')}

    def renderArticle(self, article, locale):
        meta = article.metadata
        fields = self._fields(meta)
        image = meta.get('featured_image')
        alt = str(meta.get('featured_image_alt', fields['title'])) if image else self.articleLayout['fallback_alt']

        body = HTMLDocument.parseFragment(self.markdown(article.body))
        payload = self.pages.render(
            'article-fresh.html',
            **fields,
            page={**self.articleLayout, 'lang': locale.language},
            cover=str(image) if image else self.articleLayout['fallback_image'],
            alt=alt,
            article_body=str(body),
            site_locale=locale.key,
        )

        return self.pages.applyStylesheetVersion(payload, self.styleVersion)

    def writeArticles(self, site, catalog):
        count = 0
        for locale in catalog.config.locales.values():
            for entry in catalog.forLocale(locale.key).ordered:
                if entry.historical:
                    continue

                article = entry.article
                destination = site / locale.prefix / article.route / 'index.html'
                if destination.exists():
                    raise ValueError(f'Slug conflicts with an existing route: {destination}')

                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(self.renderArticle(article, locale).encode('utf8'))
                count += 1

        return count
