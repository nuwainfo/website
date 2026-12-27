"""Give historical article pages the title and summary of their own source."""


class ArticlePresentation:
    _HEADING = '.stunning-header-content > h1.page-title'

    @classmethod
    def apply(cls, document, article):
        title = str(article.metadata['title']).strip()
        document.title.string = f'{title} | Nuwa Information'

        heading = document.select_one(cls._HEADING)
        if heading is not None:
            heading.string = title

        description = ' '.join(str(article.metadata.get('description') or '').split())
        summary = document.head.select_one('meta[name="description"]')
        if description and summary is not None:
            summary['content'] = description
