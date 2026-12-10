"""Fresh article sources shared by the private Nuwa renderers."""

from pathlib import Path

from nuwa_cms import ArticleCatalog


class NuwaArticleCatalog(ArticleCatalog):
    @classmethod
    def validateSources(cls, root, localeKeys):
        for localeKey in localeKeys:
            tuple(cls(root, localeKey).readArticles())

    def __init__(self, root: Path, localeKey):
        super().__init__(root / 'content' / localeKey / 'blog/posts', recursive=False)
