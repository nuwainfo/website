"""Read the locale editions of corporate content without copying layouts or routes."""

from dataclasses import replace
import json
from pathlib import PurePosixPath
import re

from bs4 import Comment

from HTMLDocument import HTMLDocument


class LocaleCopy:
    _HAN = re.compile(r'[\u3400-\u9fff]')
    _ABOUT_IMAGE_DESCRIPTIONS = {
        '09-story-company.svg': '公司發展歷程插圖',
        'timeline-2013.svg': '企業軟體開發與資料模型插圖',
        'timeline-2015.svg': '網站、電子商務與數位行銷插圖',
        'timeline-2019.svg': '海外專案與全球合作插圖',
        'timeline-2024.svg': '檔案交付、郵件與流程自動化插圖',
        'timeline-2027.svg': '人員與 AI 助理協作插圖',
        '10-we-work.svg': '自主產品與企業應用插圖',
        '11-our-vision.svg': '象徵未來方向的燈塔插圖',
        'icon31.svg': '',
        'icon32.svg': '',
        'icon33.svg': '',
    }

    def __init__(self, key, phrases):
        self.key = key
        self.phrases = phrases

    def text(self, source, *, context=None):
        contextual = self.phrases.get(f'{context}:{source}') if context else None
        if contextual is not None:
            return contextual

        if source in self.phrases:
            return self.phrases[source]

        if self.phrases and self._HAN.search(source) and not source.startswith(('/', 'http:', 'https:', 'mailto:', 'tel:')):
            raise ValueError(f'Missing {self.key} corporate copy for {source!r}')

        return source

    def data(self, value):
        if isinstance(value, dict):
            return {key: self.data(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.data(item) for item in value]
        if isinstance(value, str):
            return self.text(value)

        return value

    def about(self, revision):
        if not self.phrases:
            return revision

        fragment = HTMLDocument.parseFragment(revision.body)
        for node in fragment.find_all(string=True):
            if isinstance(node, Comment) or node.parent.name in ('script', 'style') or not node.strip():
                continue

            source = node.strip()
            copy = self.text(source)
            if copy != source:
                before = node[:len(node) - len(node.lstrip())]
                after = node[len(node.rstrip()):]
                node.replace_with(before + copy + after)

        for img in fragment.select('img[src]'):
            name = PurePosixPath(img['src']).name
            if name in self._ABOUT_IMAGE_DESCRIPTIONS:
                img['alt'] = self.text(self._ABOUT_IMAGE_DESCRIPTIONS[name])

        return replace(revision, title=self.text(revision.title), body=str(fragment))


class CorporateCopies:
    _FILES = {'home': 'homepage.json', 'services': 'services.json', 'site_brand': 'site-brand.json'}

    def __init__(self, root, config, records):
        self.defaultLocale = config.defaultLocale
        self._copies = {}
        self._data = {}
        original = {name: records.settings(fileName) for name, fileName in self._FILES.items()}

        for locale in config.locales.values():
            path = root / 'content' / locale.key / 'corporate' / 'phrases.json'
            phrases = {} if locale.key == self.defaultLocale else json.loads(path.read_text(encoding='utf-8'))
            if locale.key != self.defaultLocale and not phrases:
                raise ValueError(f'Empty corporate copy: {path}')
            if not isinstance(phrases, dict) or any(not isinstance(text, str) for text in phrases.values()):
                raise ValueError(f'Expected a dictionary of localized strings: {path}')

            copy = LocaleCopy(locale.key, phrases)
            self._copies[locale.key] = copy
            self._data[locale.key] = {name: copy.data(value) for name, value in original.items()}

    def forLocale(self, key):
        return self._copies[key]

    def data(self, key):
        return self._data[key]
