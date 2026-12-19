"""Shared HTML document and fragment parsing backed by lxml."""

import re

from bs4 import BeautifulSoup


class HTMLDocument:
    PARSER = 'lxml'
    FRAGMENT_PARSER = 'html.parser'
    _TEMPLATE_SPACING_TAGS = {'div', 'pre', 'textarea'}
    _REFRESH_PATTERN = re.compile(r'^refresh$', re.I)

    @classmethod
    def parse(cls, markup):
        return BeautifulSoup(markup, cls.PARSER)

    @classmethod
    def parseFragment(cls, markup):
        return BeautifulSoup(markup, cls.FRAGMENT_PARSER)

    @classmethod
    def parseTemplatedFragment(cls, markup):
        return BeautifulSoup(markup, cls.FRAGMENT_PARSER, preserve_whitespace_tags=cls._TEMPLATE_SPACING_TAGS)

    @classmethod
    def read(cls, path):
        return cls.parse(path.read_text(encoding='utf-8', errors='replace'))

    @classmethod
    def write(cls, path, document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(document), encoding='utf-8')

    @classmethod
    def isRefreshRedirect(cls, document):
        return document.find('meta', attrs={'http-equiv': cls._REFRESH_PATTERN}) is not None
