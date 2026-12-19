"""Create a small, isolated site for real publishing lifecycle tests."""

from copy import deepcopy
from base64 import b64decode
import hashlib
import io
import json
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

from bs4 import BeautifulSoup
import yaml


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
        self.snapshot = self.root / '.snapshot'
        self.archive = self.root / 'content/zh-hant/blog/archive'

    def prepare(self):
        self._copySource()
        packed = b''.join(path.read_bytes() for path in sorted(self.snapshot.glob('html-*.part')))
        with ZipFile(io.BytesIO(packed)) as original:
            listing = BeautifulSoup(original.read('zh-hant/blog/index.html'), 'html.parser')
            cards = listing.select('.posts-wrapper article.entry.post-standard h2.post-title a[href]')
            if not cards:
                raise ValueError('The baseline listing must provide an article template')

            detail = self._detailTemplate(original, cards)
            details = self._writeArticles(cards, detail)
            payload = self._packPages(original, listing, details)

        self._writeBaseline(payload)

        routePath = self.root / 'data/legacy-routes.json'
        routes = json.loads(routePath.read_text(encoding='utf-8'))
        routes['pages'] = {}
        routes['capture_links'] = {}
        routePath.write_text(json.dumps(routes), encoding='utf-8')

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

    @staticmethod
    def _detailTemplate(original, cards):
        for card in cards:
            slug = unquote(urlsplit(card['href']).path).removesuffix('index.html').rstrip('/').split('/')[-1]
            candidate = original.read(f'zh-hant/blog/{slug}/index.html')
            document = BeautifulSoup(candidate, 'html.parser')
            if document.select_one('.post-pagination .btn-prev-wrap') and document.select_one(
                    '.post-pagination .btn-next-wrap'):
                return candidate

        raise ValueError('The baseline listing must provide an article navigation template')

    def _writeArticles(self, cards, detail):
        template = deepcopy(cards[0].find_parent('article'))
        container = cards[0].find_parent('article').parent
        for card in cards:
            card.find_parent('article').decompose()

        for path in self.archive.glob('*.md'):
            path.unlink()

        details = {}
        for index in range(1, 7):
            slug = f'fixture-article-{index}'
            metadata = {'slug': slug, 'title': f'Fixture article {index}', 'date': '2020-01-01',
                        'description': 'A synthetic test article', 'author': 'Fixture author',
                        'categories': ['Fixture'], 'tags': ['Fixture']}
            path = self.archive / f'{slug}.md'
            path.write_text('---\n' + yaml.safe_dump(metadata, allow_unicode=True) +
                            '---\n\nFixture article body.\n', encoding='utf-8')

            entry = deepcopy(template)
            card = entry.select_one('h2.post-title a[href]')
            card['href'] = f'{slug}/index.html'
            card.string = metadata['title']
            container.append(entry)
            details[f'zh-hant/blog/{slug}/index.html'] = detail

        return details

    @staticmethod
    def _packPages(original, listing, details):
        output = io.BytesIO()
        with ZipFile(output, 'w', ZIP_DEFLATED) as reduced:
            for name in original.namelist():
                if name.startswith('zh/blog/'):
                    continue
                if name == 'zh-hant/blog/index.html':
                    reduced.writestr(name, str(listing))
                elif not name.startswith('zh-hant/blog/'):
                    reduced.writestr(name, original.read(name))

            for name, body in details.items():
                reduced.writestr(name, body)

        return output.getvalue()

    def _writeBaseline(self, payload):
        for path in self.snapshot.glob('html-*.part'):
            path.unlink()

        (self.snapshot / 'html-000.part').write_bytes(payload)
        manifestPath = self.snapshot / 'manifest.json'
        manifest = json.loads(manifestPath.read_text(encoding='utf-8'))
        manifest['html'].update({'sha256': hashlib.sha256(payload).hexdigest(),
                                 'size': len(payload), 'parts': ['html-000.part']})
        manifestPath.write_text(json.dumps(manifest), encoding='utf-8')
