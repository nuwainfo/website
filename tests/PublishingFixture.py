"""Create a small, isolated site for real publishing lifecycle tests."""

from base64 import b64decode
from copy import deepcopy
import json
from pathlib import Path
import shutil

import yaml

from CorporateRecords import CorporateRecords
from HTMLDocument import HTMLDocument


class PublishingFixture:
    @staticmethod
    def writeCover(root):
        path = Path(root) / 'content/assets/publishing-test.png'
        path.write_bytes(b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8'
                                   '/x8AAwMCAO+/a1sAAAAASUVORK5CYII='))
        return path

    def __init__(self, source, root):
        self.source = Path(source)
        self.root = Path(root)
        self.corporate = self.root / 'content/corporate'
        self.archive = self.root / 'content/zh-hant/blog/archive'

    def prepare(self):
        self._copySource()
        records = CorporateRecords(self.root)
        blog = list(records.read('blog'))
        headings = {record['path']: record for record in blog}
        listing = headings['zh-hant/blog/index.html']
        builtIn = next(records.read('catalog'))
        detail = headings['zh-hant/' + builtIn['route'] + 'index.html']
        syntheticPages, syntheticEntries = self._writeArticles(builtIn, detail)

        self._replaceRecords('blog', [listing, *syntheticPages])
        self._replaceRecords('catalog', syntheticEntries)
        redirects = [record for record in records.read('redirects') if not record['path'].startswith('zh/blog/')]
        self._replaceRecords('redirects', redirects)

        routePath = self.root / 'data/legacy-routes.json'
        routes = json.loads(routePath.read_text(encoding='utf8'))
        routes['pages'] = {}
        routes['capture_links'] = {}
        routePath.write_text(json.dumps(routes), encoding='utf8')

    def _copySource(self):
        ignored = ['.git', '.deps', 'site', 'static', '__pycache__', '.venv', 'test-reports', '.site-build-*', '.site-backup-*']
        if self.root.resolve().is_relative_to(self.source.resolve()):
            ignored.append(self.root.resolve().relative_to(self.source.resolve()).parts[0])

        shutil.copytree(self.source, self.root, ignore=shutil.ignore_patterns(*ignored))
        for path in (self.root / 'content').glob('*/blog/posts/*.md'):
            path.unlink()

        loader = self.source / 'static/js/umami-loader.js'
        target = self.root / 'static/js/umami-loader.js'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(loader, target)

    def _replaceRecords(self, kind, records):
        directory = self.corporate / kind
        for batch in directory.glob('*.jsonl'):
            batch.unlink()

        data = ''.join(json.dumps(record, ensure_ascii=False) + '\n' for record in records)
        (directory / '00.jsonl').write_text(data, encoding='utf8')

    def _writeArticles(self, existing, detail):
        for path in self.archive.glob('*.md'):
            path.unlink()

        baseCard = HTMLDocument.parseFragment(existing['card']).article
        pages, catalog = [], []
        for index in range(1, 7):
            slug = f'fixture-article-{index}'
            route = f'blog/{slug}/'
            title = f'Fixture article {index}'
            body = 'Fixture article body.'
            metadata = {'slug': slug, 'title': title, 'date': '2020-01-01',
                        'description': 'A synthetic test article', 'author': 'Fixture author',
                        'categories': ['Fixture'], 'tags': ['Fixture']}
            path = self.archive / f'{slug}.md'
            path.write_text('---\n' + yaml.safe_dump(metadata, allow_unicode=True) +
                            f'---\n\n{body}\n', encoding='utf8')

            card = deepcopy(baseCard)
            anchor = card.select_one('h2.post-title a[href]')
            anchor['href'] = f'/zh-hant/{route}'
            anchor.string = title
            catalog.append({'route': route, 'groups': [], 'card': str(card), 'search_title': title,
                            'search_body': body})
            pages.append({**detail, 'path': f'zh-hant/{route}index.html', 'edit_source': detail['path']})

        return pages, catalog
